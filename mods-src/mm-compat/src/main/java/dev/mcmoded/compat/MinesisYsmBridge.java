package dev.mcmoded.compat;

import net.minecraft.server.MinecraftServer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.server.ServerStoppingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.UUID;

/// Minesis × YSM (решение владельца 08.12): мимик носит YSM-модель игрока, чей образ принял.
/// Minesis не знает про YSM, а форк YSM — про Minesis, поэтому связка живёт здесь:
/// 1) следим за мимиками на сервере (EntityJoinLevelEvent по registry name);
/// 2) каждые 10 тиков читаем у мимика образ (appearance-донор — как скин у автора; если его нет — цель)
///    и говорим форку YSM «эта сущность носит модель этого игрока» — дальше он сам рассылает модель клиентам;
/// 3) в hostile-режиме (трансформация в hunt-модель) связь снимается — мимик рисуется родным рендером.
/// Оба мода необязательны: нет Minesis или стоит YSM без этого механизма (2.6.5) — мост бездействует.
public final class MinesisYsmBridge {
    private static final Logger LOGGER = LogManager.getLogger("MM Compat Minesis YSM");
    private static final String ENTITY_ID = "minesis:minesis_entity";
    private static final String MINESIS_ENTITY_CLASS = "com.minesis.entity.MinesisEntity";
    private static final String YSM_SERVICE_CLASS = "com.elfmcys.ysm.model.service.PlayerLikeModelService";
    private static final int POLL_TICKS = 10;
    private static final int WARN_INTERVAL_TICKS = 200;

    private static final List<Entity> MIMICS = new ArrayList<>();
    private static int lastWarnTick = Integer.MIN_VALUE / 2;

    private static Method appearanceMethod;
    private static Method targetMethod;
    private static Method hostileMethod;
    private static Method setAppearanceMethod;
    private static boolean resolved;

    private MinesisYsmBridge() {
    }

    private static boolean isMinesis(Entity entity) {
        return entity != null && ENTITY_ID.equals(EntityType.getKey(entity.getType()).toString());
    }

    /// Один раз находим методы обоих модов. Чего-то нет (старый YSM, другая версия Minesis) — мост выключен.
    private static void resolve() {
        if (resolved) {
            return;
        }
        resolved = true;
        if (!ModList.get().isLoaded("minesis") || !ModList.get().isLoaded("ysm")) {
            return;
        }
        try {
            Class<?> minesis = Class.forName(MINESIS_ENTITY_CLASS);
            appearanceMethod = minesis.getMethod("getAppearancePlayerUUID");
            targetMethod = minesis.getMethod("getTargetPlayerUUID");
            hostileMethod = minesis.getMethod("isHostileModeActive");
            setAppearanceMethod = Class.forName(YSM_SERVICE_CLASS).getMethod("setAppearance", Entity.class, UUID.class);
        } catch (ReflectiveOperationException e) {
            LOGGER.info("YSM player presentation API is unavailable, the mimic keeps its host skin ({})", e.toString());
        }
    }

    @SubscribeEvent
    public static void onEntityJoin(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide() || !isMinesis(event.getEntity())) {
            return;
        }
        resolve();
        if (setAppearanceMethod != null && !MIMICS.contains(event.getEntity())) {
            MIMICS.add(event.getEntity());
        }
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || MIMICS.isEmpty()) {
            return;
        }
        MinecraftServer server = event.getServer();
        if (server == null || server.getTickCount() % POLL_TICKS != 0) {
            return;
        }
        Iterator<Entity> iterator = MIMICS.iterator();
        while (iterator.hasNext()) {
            Entity mimic = iterator.next();
            if (mimic.isRemoved() || mimic.level().getServer() != server) {
                iterator.remove();
                continue;
            }
            present(server, mimic);
        }
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        MIMICS.clear();
    }

    private static void present(MinecraftServer server, Entity mimic) {
        try {
            boolean hostile = (boolean) hostileMethod.invoke(mimic);
            UUID player = null;
            if (!hostile) {
                player = (UUID) appearanceMethod.invoke(mimic);
                if (player == null) {
                    player = (UUID) targetMethod.invoke(mimic);
                }
            }
            setAppearanceMethod.invoke(null, mimic, player);
        } catch (IllegalAccessException | InvocationTargetException | RuntimeException e) {
            // Опрос идёт каждые 10 тиков — повторную ошибку пишем в лог не чаще раза в 10 секунд.
            if (server.getTickCount() - lastWarnTick >= WARN_INTERVAL_TICKS) {
                lastWarnTick = server.getTickCount();
                LOGGER.warn("Minesis → YSM presentation failed, retrying later", e);
            }
        }
    }
}

package dev.mcmoded.compat;

import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ClientChatEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

import java.lang.reflect.Method;
import java.util.function.Consumer;

/// «Глаза вспыхивают при сообщении в чат» для YSM 3.x (модель — mods-src/ysm-priestess, переменная v.roaming.chat_glow).
/// В 2.x сервер ставил переменную модели командой /ysm molang execute. В 3.x этой команды нет — её убрали специально:
/// сервер больше не рассылает клиентам molang-выражения, а до других игроков доходят только roaming-переменные,
/// и пишет их сам клиент. Поэтому клиент игрока, отправившего сообщение, сам ставит переменную у своей модели
/// (так же, как /ysmclient molang execute) и снимает её через 2,5 с — YSM сам относит значение серверу и остальным.
/// С YSM 2.x не активируется: там остаётся серверный скрипт ysm_chat_glow.js.
public final class YsmChatGlow {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final String VARIABLE = "v.roaming.chat_glow";
    private static final int GLOW_TICKS = 50;
    private static final long WARN_INTERVAL_MS = 60_000L;

    private static Method executeTransient;
    private static Object localExecute;
    private static Capability<?> playerCapability;
    private static boolean resolved;
    private static LocalPlayer glowingPlayer;
    private static int glowingUntilTick;
    private static long lastWarnMillis = Long.MIN_VALUE / 2;

    private YsmChatGlow() {
    }

    public static void register() {
        // Вызывать только на физическом клиенте: класс ссылается на net.minecraft.client.
        if (FMLEnvironment.dist == Dist.CLIENT && YsmLegacyModels.isYsm3()) {
            MinecraftForge.EVENT_BUS.register(YsmChatGlow.class);
        }
    }

    @SubscribeEvent
    public static void onClientChat(ClientChatEvent event) {
        if (event.getMessage().startsWith("/")) {
            return;
        }
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null && write(player, "1")) {
            glowingPlayer = player;
            glowingUntilTick = player.tickCount + GLOW_TICKS;
        }
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END || glowingPlayer == null) {
            return;
        }
        LocalPlayer player = Minecraft.getInstance().player;
        if (player == glowingPlayer && player.tickCount < glowingUntilTick) {
            return;
        }
        // После смерти или смены мира у нового игрока новая модель — там гасить нечего.
        if (player == glowingPlayer) {
            write(player, "0");
        }
        glowingPlayer = null;
    }

    /// Один раз находим API YSM. Чего-то нет (другая сборка 3.x) — вспышка просто выключена.
    private static void resolve() {
        resolved = true;
        try {
            Class<?> privilegeClass = Class.forName("com.elfmcys.ysm.expression.aot.TransientExpressionSession$Privilege");
            for (Object constant : privilegeClass.getEnumConstants()) {
                if ("LOCAL_EXECUTE".equals(((Enum<?>) constant).name())) {
                    localExecute = constant;
                }
            }
            executeTransient = Class.forName("com.elfmcys.ysm.client.entity.AnimatableEntity")
                .getMethod("executeTransient", String.class, privilegeClass, boolean.class, Consumer.class);
            playerCapability = (Capability<?>) Class.forName("com.elfmcys.ysm.capability.PlayerAnimatableCapabilityProvider")
                .getField("CAP").get(null);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError e) {
            LOGGER.info("mm_compat: API molang клиента YSM недоступен, вспышка глаз в чате выключена ({})", e.toString());
        }
    }

    private static boolean write(LocalPlayer player, String value) {
        if (!resolved) {
            resolve();
        }
        if (executeTransient == null || localExecute == null || playerCapability == null) {
            return false;
        }
        Object target = player.getCapability(playerCapability).orElse(null);
        if (target == null) {
            return false;
        }
        try {
            return (boolean) executeTransient.invoke(target, VARIABLE + " = " + value, localExecute, false, null);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError e) {
            if (System.currentTimeMillis() - lastWarnMillis >= WARN_INTERVAL_MS) {
                lastWarnMillis = System.currentTimeMillis();
                LOGGER.warn("mm_compat: не удалось установить {} = {} ({})", VARIABLE, value, e.toString());
            }
            return false;
        }
    }
}

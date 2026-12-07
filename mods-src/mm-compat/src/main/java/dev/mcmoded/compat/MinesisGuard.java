package dev.mcmoded.compat;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingChangeTargetEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;

/// Minesis мимик (решение владельца 07.12): образ мимика — далёкий игрок-донор (авторская логика
/// мода, не трогаем). Гварды: (1) никакие мобы не таргетят мимика и не бьют его — чтобы чужие
/// хоррор-мобы и зомби не ломали «спектакль» мимика и не убивали его раньше времени; (2) игроки
/// бить мимика могут (провокация — штатная механика мода). Если мода нет — события не встречаются,
/// проверка по registry name дешёвая.
public final class MinesisGuard {
    private static final String ENTITY_ID = "minesis:minesis_entity";

    private MinesisGuard() {
    }

    private static boolean isMinesis(net.minecraft.world.entity.Entity entity) {
        return entity != null && ENTITY_ID.equals(EntityType.getKey(entity.getType()).toString());
    }

    /// Мобы не выбирают мимика целью — мимик «не участвует» в драках мобов.
    @SubscribeEvent
    public static void onChangeTarget(LivingChangeTargetEvent event) {
        if (event.getEntity().level().isClientSide()) return;
        if (!(event.getNewTarget() instanceof Mob target)) return;
        if (!isMinesis(target)) return;
        // attacker — любой моб: не позволяем мобам начинать драку с мимиком
        if (event.getEntity() instanceof Mob) {
            event.setCanceled(true);
        }
    }

    /// Мобы не наносят мимику урон — его может убить только игрок (или окружение).
    @SubscribeEvent
    public static void onMobAttack(LivingAttackEvent event) {
        if (!(event.getEntity() instanceof Mob target)) return;
        if (!isMinesis(target)) return;
        if (event.getSource().getEntity() instanceof Mob) {
            event.setCanceled(true);
        }
    }
}

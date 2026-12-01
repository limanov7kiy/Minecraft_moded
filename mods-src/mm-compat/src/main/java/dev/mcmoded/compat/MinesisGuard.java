package dev.mcmoded.compat;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.living.LivingChangeTargetEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;

/// Minesis: мимик не выбирает limanov7kiy целью (решение владельца 01.12). Спавн-фильтр — в
/// MinesisPlayerFilterMixin (жертва и донор внешности); здесь страховка на случай провокации:
/// если limanov7kiy сам ударит мимика, смена цели на него отменяется. Если мода нет — сущности
/// мода не встречаются, проверка по registry name дешёвая.
public final class MinesisGuard {
    private static final String ENTITY_ID = "minesis:minesis_entity";
    private static final String IGNORED = "limanov7kiy";

    private MinesisGuard() {
    }

    @SubscribeEvent
    public static void onChangeTarget(LivingChangeTargetEvent event) {
        if (!(event.getNewTarget() instanceof Player player) || player.level().isClientSide()) return;
        if (!(event.getEntity() instanceof Monster monster)) return;
        if (!ENTITY_ID.equals(EntityType.getKey(monster.getType()).toString())) return;
        if (IGNORED.equalsIgnoreCase(player.getGameProfile().getName())) {
            event.setCanceled(true);
        }
    }
}

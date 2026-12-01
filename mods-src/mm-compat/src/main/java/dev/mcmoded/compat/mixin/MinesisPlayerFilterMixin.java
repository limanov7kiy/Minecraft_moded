package dev.mcmoded.compat.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Minesis 2.0.2 (решение владельца 01.12): мимик копирует скин и ник игрока и преследует его —
 * игрока limanov7kiy он должен полностью игнорировать. Опции игнора у мода нет.
 * Redirect на PlayerList.m_11314_ не сматчился (@Pseudo + SRG-инструкция, краш CONSTRUCT 16:13
 * «(0/1) succeeded»), поэтому инжекты по именам методов ServerEvents, без @At на инструкции:
 * 1) spawnNaturalMinesisNearPlayer(targetPlayer) — жертва: отмена спавна, если targetPlayer — limanov7kiy;
 * 2) findDistantAppearanceSource(targetPlayer) — донор внешности: если кандидатом стал limanov7kiy,
 *    возврат null — спавн отменяется (в их коде null = «нет подходящего донора»).
 * Голосовой «ответ» мимика limanov7kiy остаётся возможен, если мимик случайно оказался рядом
 * (спавн рядом с ним и преследование исключены) — принято как остаточный риск.
 */
@Pseudo
@Mixin(targets = "com.minesis.ServerEvents", remap = false)
public abstract class MinesisPlayerFilterMixin {
    @Unique
    private static final String mm_compat$IGNORED = "limanov7kiy";

    @Unique
    private static boolean mm_compat$isIgnored(Player player) {
        return player != null && mm_compat$IGNORED.equalsIgnoreCase(player.getGameProfile().getName());
    }

    @Inject(method = "spawnNaturalMinesisNearPlayer", at = @At("HEAD"), cancellable = true, remap = false, require = 1)
    private static void mm_compat$noIgnoredVictim(Player targetPlayer, CallbackInfo ci) {
        if (mm_compat$isIgnored(targetPlayer)) {
            ci.cancel();
        }
    }

    @Inject(method = "findDistantAppearanceSource", at = @At("RETURN"), cancellable = true, remap = false, require = 1)
    private static void mm_compat$noIgnoredAppearance(Player appearanceSource, CallbackInfoReturnable<Player> cir) {
        if (mm_compat$isIgnored(appearanceSource)) {
            cir.setReturnValue(null);
        }
    }
}

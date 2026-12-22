package dev.mcmoded.compat.mixin;

import dev.mcmoded.compat.WaveSoundFix;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/// См. WaveSoundFix: мобы волны без собственных звуков урона/смерти получают generic «ух» Стива.
/// Инжекты в HEAD геттеров звука: наш профиль (по namespace мода) — подменяем, иначе vanilla-ветка.
@Mixin(LivingEntity.class)
public abstract class WaveSoundFixMixin {

    @Inject(method = "getHurtSound(Lnet/minecraft/world/damage/DamageSource;)Lnet/minecraft/sounds/SoundEvent;",
            at = @At("HEAD"), cancellable = true)
    private void mm_compat$waveHurt(DamageSource source, CallbackInfoReturnable<SoundEvent> cir) {
        SoundEvent sound = WaveSoundFix.resolve((LivingEntity) (Object) this, "hurt");
        if (sound != null) {
            cir.setReturnValue(sound);
        }
    }

    @Inject(method = "getDeathSound()Lnet/minecraft/sounds/SoundEvent;", at = @At("HEAD"), cancellable = true)
    private void mm_compat$waveDeath(CallbackInfoReturnable<SoundEvent> cir) {
        SoundEvent sound = WaveSoundFix.resolve((LivingEntity) (Object) this, "death");
        if (sound != null) {
            cir.setReturnValue(sound);
        }
    }

    @Inject(method = "getAmbientSound()Lnet/minecraft/sounds/SoundEvent;", at = @At("HEAD"), cancellable = true)
    private void mm_compat$waveAmbient(CallbackInfoReturnable<SoundEvent> cir) {
        SoundEvent sound = WaveSoundFix.resolve((LivingEntity) (Object) this, "ambient");
        if (sound != null) {
            cir.setReturnValue(sound);
        }
    }
}

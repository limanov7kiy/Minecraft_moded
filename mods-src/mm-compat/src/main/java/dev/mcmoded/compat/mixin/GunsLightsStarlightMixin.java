package dev.mcmoded.compat.mixin;

import ca.spottedleaf.starlight.common.light.BlockStarLightEngine;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import dev.mcmoded.compat.GunsLightsStarlight;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/// TaCZ x Guns Lights Addon под Starlight — см. {@link dev.mcmoded.compat.GunsLightsStarlight}.
/// Starlight читает светимость блока через `BlockState.getLightEmission` в двух местах; туда подмешиваем свет из реестра мода.
/// Только на потоке клиента — как и сам мод в своём миксине.
@Mixin(BlockStarLightEngine.class)
public abstract class GunsLightsStarlightMixin {
    @WrapOperation(method = {"checkBlock", "calculateLightValue"},
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/block/state/BlockState;getLightEmission(Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/core/BlockPos;)I"))
    private int mm_compat$withGunLights(BlockState state, BlockGetter level, BlockPos pos, Operation<Integer> original) {
        int vanilla = original.call(state, level, pos);
        if (!Minecraft.getInstance().isSameThread()) return vanilla;
        int light = GunsLightsStarlight.emission(pos.asLong());
        return light > vanilla ? light : vanilla;
    }
}

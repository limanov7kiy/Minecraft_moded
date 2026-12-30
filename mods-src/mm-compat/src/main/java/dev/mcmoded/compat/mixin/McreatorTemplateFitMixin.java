package dev.mcmoded.compat.mixin;

import dev.mcmoded.compat.TemplateFit;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * The Shade 1.4.1 и ConRad's Scary Spiders (оба — MCreator): фича «structure_feature» ставит NBT-шаблон в случайную точку
 * чанка без проверки границ региона генерации — блоки дальше 3×3 чанков Forge отбрасывает с ошибкой «Detected setBlock
 * in a far chunk» (тоннели и гнёзда обрезаны, в журнале тысячи строк). Вызов placeInWorld в place перехватывается, и шаблон
 * ставится из точки, где он целиком помещается в регионе (TemplateFit); вне генерации мира — без изменений.
 * Имена SRG: place = m_142674_, placeInWorld = m_230328_ (remap = false, как у других миксинов mm-compat).
 */
@Pseudo
@Mixin(targets = {"net.mcreator.theshade.world.features.StructureFeature",
                  "net.mcreator.radioactivespiders.world.features.StructureFeature"}, remap = false)
public abstract class McreatorTemplateFitMixin {
    @Redirect(method = "m_142674_", remap = false, require = 1,   // в конфиге defaultRequire 0 — пусть неудача будет видна в логе
        at = @At(value = "INVOKE", remap = false,
            target = "Lnet/minecraft/world/level/levelgen/structure/templatesystem/StructureTemplate;m_230328_(Lnet/minecraft/world/level/ServerLevelAccessor;Lnet/minecraft/core/BlockPos;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/levelgen/structure/templatesystem/StructurePlaceSettings;Lnet/minecraft/util/RandomSource;I)Z"))
    private boolean mm_compat$placeWholeTemplate(StructureTemplate template, ServerLevelAccessor level, BlockPos pos, BlockPos pivot,
            StructurePlaceSettings settings, RandomSource random, int flags) {
        BlockPos fitted = TemplateFit.fit((Object) this, level, pos, template, settings, random);
        return template.placeInWorld(level, fitted, fitted, settings, random, flags);
    }
}

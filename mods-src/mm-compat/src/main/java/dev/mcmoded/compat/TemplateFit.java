package dev.mcmoded.compat;

import com.mojang.logging.LogUtils;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import org.slf4j.Logger;

import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Фичи-шаблоны модов на MCreator (The Shade 1.4.1 — тоннели, ConRad's Scary Spiders — гнёзда): place ставит NBT-шаблон
 * в случайную точку чанка со случайным поворотом и отражением. На этапе фич писать можно только в свой чанк и 8 соседних
 * (ChunkStatus.FEATURES создаёт WorldGenRegion с радиусом записи 1; сам регион при этом 17×17 чанков — соседние нужны
 * фичам для чтения, и hasChunk на них отвечает «да», поэтому границу записи из него не узнать); для блоков дальше Forge
 * пишет «Detected setBlock in a far chunk» (1208 строк за 3,5 минуты после сброса мира 30.12, 6140 за прогон 29.12)
 * и не ставит их — тоннель длиной 32 в зоне 48 блоков помещался целиком лишь при 2 из 16 положениях на ось.
 * Здесь шаблон сдвигается так, чтобы его коробка целиком лежала в зоне записи: если и так помещается — точка не меняется,
 * иначе новая точка равномерно выбирается среди тех, где шаблон помещается. При повороте на 90°/180° коробка шаблона
 * уходит в отрицательные координаты от точки постановки — учтено через реальную коробку (getBoundingBox с настройками).
 * Шаблон больше зоны центрируется (обрезка симметричная и минимальная); у обоих модов самые большие — 32 блока.
 */
public final class TemplateFit {
    private static final Logger LOG = LogUtils.getLogger();
    /** Радиус записи на этапе фич (ChunkStatus.FEATURES → new WorldGenRegion(…, 1)): свой чанк и по одному соседу в каждую сторону. */
    private static final int WRITE_RADIUS = 1;
    private static long shifted;
    /** Классы фич, для которых уже написана строка журнала — по одной на мод (The Shade, ConRad's Scary Spiders). */
    private static final Set<String> LOGGED = ConcurrentHashMap.newKeySet();

    private TemplateFit() {}

    public static BlockPos fit(Object feature, ServerLevelAccessor level, BlockPos pos, StructureTemplate template, StructurePlaceSettings settings, RandomSource random) {
        if (!(level instanceof WorldGenRegion region)) return pos;
        BoundingBox box = template.getBoundingBox(settings, pos);
        int width = box.maxX() - box.minX() + 1, depth = box.maxZ() - box.minZ() + 1;
        int cx = region.getCenter().x, cz = region.getCenter().z;
        int minX = (cx - WRITE_RADIUS) * 16, maxX = (cx + WRITE_RADIUS + 1) * 16 - 1;
        int minZ = (cz - WRITE_RADIUS) * 16, maxZ = (cz + WRITE_RADIUS + 1) * 16 - 1;
        int x = pick(pos.getX(), box.minX() - pos.getX(), width, minX, maxX, random);
        int z = pick(pos.getZ(), box.minZ() - pos.getZ(), depth, minZ, maxZ, random);
        if (x == pos.getX() && z == pos.getZ()) return pos;
        shifted++;
        if (LOGGED.add(feature.getClass().getName()))
            LOG.info("[mm_compat] {}: шаблон-фича MCreator ставится целиком в зоне записи генерации, первый сдвиг {} {} {} -> {} {} {} ({}x{}), всего сдвигов {}",
                feature.getClass().getName(), pos.getX(), pos.getY(), pos.getZ(), x, pos.getY(), z, width, depth, shifted);
        return new BlockPos(x, pos.getY(), z);
    }

    /** Диапазон точек постановки [lo, hi]: точка + сдвиг коробки ≥ min и точка + сдвиг коробки + размер − 1 ≤ max. */
    private static int pick(int origin, int boxShift, int size, int min, int max, RandomSource random) {
        int lo = min - boxShift, hi = max - size + 1 - boxShift;
        if (lo > hi) lo = hi = (min + max - size + 1) / 2 - boxShift;
        if (origin >= lo && origin <= hi) return origin;
        return lo + random.nextInt(hi - lo + 1);
    }
}

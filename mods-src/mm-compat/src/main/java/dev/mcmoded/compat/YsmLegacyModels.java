package dev.mcmoded.compat;

import com.mojang.logging.LogUtils;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.fml.loading.FMLPaths;
import org.slf4j.Logger;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.HashSet;
import java.util.Set;
import java.util.SortedSet;
import java.util.TreeSet;

/// YSM 3.x читает модели только из <игра>/ysm/model, а сборка держит их в config/yes_steve_model/custom
/// (формат 2.x, туда же их кладёт packwiz). Старый каталог 3.x не смотрит и сам не переносит, поэтому переносим
/// модели до первого скана каталога: новые добавляем, изменившие размер обновляем, пропавшие из сборки убираем
/// (список перенесённого — config/mm_compat-ysm-model-mirror.txt; файлы, положенные в ysm/model руками, не трогаем).
/// Скан YSM идёт уже в FMLCommonSetupEvent, поэтому перенос делается в конструкторе нашего мода.
/// Работает только на выделенном сервере и только с YSM 3.x; с 2.6.5 ничего не делает.
public final class YsmLegacyModels {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final Path SOURCE = Path.of("config", "yes_steve_model", "custom");
    private static final Path TARGET = Path.of("ysm", "model");
    private static final Path MIRROR_LIST = Path.of("config", "mm_compat-ysm-model-mirror.txt");

    private YsmLegacyModels() {
    }

    public static void migrate() {
        if (FMLEnvironment.dist != Dist.DEDICATED_SERVER || !isYsm3()) {
            return;
        }
        try {
            Result result = mirror(FMLPaths.GAMEDIR.get());
            if (result.copied() + result.removed() > 0) {
                LOGGER.info("mm_compat: модели YSM 2.x перенесены в {}: добавлено/обновлено {}, удалено {}",
                    TARGET, result.copied(), result.removed());
            } else {
                LOGGER.debug("mm_compat: модели YSM 2.x в {} уже перенесены", TARGET);
            }
        } catch (IOException | RuntimeException e) {
            LOGGER.warn("mm_compat: не удалось перенести модели YSM 2.x в {} — YSM 3.x не увидит модели сборки ({})",
                TARGET, e.toString());
        }
    }

    /// YSM 3.x — пакет com.elfmcys.ysm (в 2.x классы лежали в com.elfmcys.yesstevemodel).
    static boolean isYsm3() {
        if (!ModList.get().isLoaded("ysm")) {
            return false;
        }
        try {
            Class.forName("com.elfmcys.ysm.AssetPaths", false, YsmLegacyModels.class.getClassLoader());
            return true;
        } catch (ClassNotFoundException | LinkageError absent) {
            return false;
        }
    }

    static Result mirror(Path gameDir) throws IOException {
        Path source = gameDir.resolve(SOURCE);
        if (!Files.isDirectory(source)) {
            return new Result(0, 0);
        }
        Path target = gameDir.resolve(TARGET);
        Path listFile = gameDir.resolve(MIRROR_LIST);
        SortedSet<String> sourceFiles = new TreeSet<>();
        try (var files = Files.walk(source)) {
            for (Path file : (Iterable<Path>) files::iterator) {
                // .pw.toml — packwiz-метафайлы моделей, YSM их не читает
                if (Files.isRegularFile(file) && !file.getFileName().toString().endsWith(".pw.toml")) {
                    sourceFiles.add(source.relativize(file).toString().replace('\\', '/'));
                }
            }
        }
        Set<String> mirrored = Files.isRegularFile(listFile)
            ? new HashSet<>(Files.readAllLines(listFile, StandardCharsets.UTF_8)) : new HashSet<>();

        int copied = 0;
        for (String relative : sourceFiles) {
            Path from = source.resolve(relative);
            Path to = target.resolve(relative);
            // уже перенесённый файл сравниваем по размеру: перечитывать ~0,6 ГБ моделей при каждом старте дорого
            if (mirrored.contains(relative) && Files.isRegularFile(to) && Files.size(from) == Files.size(to)) {
                continue;
            }
            Files.createDirectories(to.getParent());
            Files.copy(from, to, StandardCopyOption.REPLACE_EXISTING);
            copied++;
        }

        int removed = 0;
        for (String relative : mirrored) {
            if (sourceFiles.contains(relative) || relative.contains("..")) {
                continue;
            }
            Path file = target.resolve(relative);
            Files.deleteIfExists(file);
            removed++;
            Path directory = file.getParent();
            while (directory != null && directory.startsWith(target) && !directory.equals(target)) {
                try (var left = Files.list(directory)) {
                    if (left.findAny().isPresent()) {
                        break;
                    }
                }
                Files.deleteIfExists(directory);
                directory = directory.getParent();
            }
        }

        if (!mirrored.equals(sourceFiles)) {
            Files.createDirectories(listFile.getParent());
            Files.write(listFile, sourceFiles, StandardCharsets.UTF_8);
        }
        return new Result(copied, removed);
    }

    record Result(int copied, int removed) {
    }
}

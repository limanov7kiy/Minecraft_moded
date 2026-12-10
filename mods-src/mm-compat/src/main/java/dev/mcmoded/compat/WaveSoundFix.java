package dev.mcmoded.compat;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.fml.loading.FMLPaths;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/// Волна пауков 02.12 (решение владельца 09.12 после жалобы игроков): у части мобов волны авторы не
/// задали звуки урона/смерти — ConRad's Scary Spiders (MCreator, ни одного ogg/sounds.json в jar),
/// ZoNiEx, ArPhEx — и LivingEntity подставляет ванильный generic «ух»/«смерть» (игроки описывают как
/// «звук Стива из старых версий»). Замена НЕ через замену файла звука, а по namespace мода:
/// config/mm_compat-wave-sound-fix.json → профиль звуков (по умолчанию radioactive_spiders →
/// ванильный шип паука). Расширяется без пересборки — добавить строку в modids (ZoNiEx/ArPhEx
/// добавляем по жалобам игроков). Ванильные пауки и Nyf's не трогаются: их ванильный шип
/// «реалистичен» через Sound Physics Remastered, и это не баг.
public final class WaveSoundFix {
    private static final Logger LOGGER = LogManager.getLogger("MM Compat WaveSoundFix");
    private static final String FILE = "mm_compat-wave-sound-fix.json";
    private static final String DEFAULT_JSON = """
        {
          "profiles": {
            "spider": {
              "hurt": "entity.spider.hurt",
              "death": "entity.spider.death",
              "ambient": "entity.spider.ambient"
            }
          },
          "modids": {
            "radioactive_spiders": "spider"
          }
        }
        """;

    private static volatile JsonObject profiles = new JsonObject();
    private static volatile Map<String, String> modids = Map.of();
    private static final Set<String> LOGGED = ConcurrentHashMap.newKeySet();
    private static volatile boolean loaded;

    private WaveSoundFix() {
    }

    private static void load() {
        if (loaded) {
            return;
        }
        synchronized (WaveSoundFix.class) {
            if (loaded) {
                return;
            }
            Path path = FMLPaths.CONFIGDIR.get().resolve(FILE);
            try {
                if (Files.notExists(path)) {
                    Files.writeString(path, DEFAULT_JSON, StandardCharsets.UTF_8);
                    LOGGER.info("WaveSoundFix: создан дефолтный {}", FILE);
                }
                JsonObject cfg = JsonParser.parseString(Files.readString(path, StandardCharsets.UTF_8)).getAsJsonObject();
                profiles = cfg.getAsJsonObject("profiles");
                JsonObject mods = cfg.getAsJsonObject("modids");
                Map<String, String> m = new java.util.HashMap<>();
                mods.entrySet().forEach(e -> m.put(e.getKey(), e.getValue().getAsString()));
                modids = Map.copyOf(m);
                LOGGER.info("WaveSoundFix: профили={}, моды={}", profiles.keySet(), modids.keySet());
            } catch (Exception e) {
                LOGGER.warn("WaveSoundFix: {} не прочитан — профиль radioactive_spiders→spider из кода ({})", FILE, e.toString());
                try {
                    profiles = JsonParser.parseString(DEFAULT_JSON).getAsJsonObject().getAsJsonObject("profiles");
                    modids = Map.of("radioactive_spiders", "spider");
                } catch (Exception ignored) {
                    profiles = new JsonObject();
                    modids = Map.of();
                }
            }
            loaded = true;
        }
    }

    /// Из миксина LivingEntity.getHurtSound/getDeathSound/getAmbientSound. kind = hurt|death|ambient.
    /// null = не наш профиль — vanilla-ветка продолжается без изменений. Любая ошибка конфига/реестра —
    /// null (звук-патч не имеет права крашить урон/смерть сущности).
    public static SoundEvent resolve(Entity entity, String kind) {
        try {
            load();
            String modid = net.minecraft.world.entity.EntityType.getKey(entity.getType()).getNamespace();
            String profile = modids.get(modid);
            if (profile == null || profiles == null || !profiles.has(profile)) {
                return null;
            }
            JsonObject p = profiles.getAsJsonObject(profile);
            if (p == null || !p.has(kind)) {
                return null;
            }
            String id = p.get(kind).getAsString();
            SoundEvent sound = ForgeRegistries.SOUND_EVENTS.getValue(new ResourceLocation(id));
            if (sound == null) {
                return null;
            }
            if (LOGGED.add(modid + ':' + kind)) {
                LOGGER.info("WaveSoundFix: {}:{}.{} → {}", modid, profile, kind, id);
            }
            return sound;
        } catch (Exception e) {
            LOGGER.warn("WaveSoundFix: resolve({}) не удался, vanilla-звук ({})", kind, e.toString());
            return null;
        }
    }
}

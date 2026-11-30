package dev.mcmoded.perf;

import com.mojang.blaze3d.platform.InputConstants;
import com.google.gson.JsonObject;
import java.util.Set;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;

/**
 * Возвращаем модам их заводские клавиши (решение владельца 30.11 вместо В28): раньше у не ванильных клавиш
 * заводское значение менялось на «Не назначено» (KeyDefaults.apply) — из-за этого у части игроков пропадало
 * управление модами. Теперь один раз при первом запуске этой версии (флаг {@code config/mm-perf-restore.json})
 * клавиши модов, стоящие на «Не назначено», возвращаются к заводским значениям из jar мода; клавиши, назначенные
 * игроком вручную, не трогаются, как и снятое им вручную при последующих запусках. Ванильные не трогаются. Кнопка «Сбросить» в «Управлении» снова возвращает
 * заводские клавиши модов.
 */
final class RestoreKeys {
    /** Имена ванильных {@code KeyMapping} 1.20.1 (net.minecraft.client.Options). */
    private static final Set<String> VANILLA = Set.of(
        "key.attack", "key.use", "key.forward", "key.left", "key.back", "key.right", "key.jump", "key.sneak", "key.sprint",
        "key.drop", "key.inventory", "key.chat", "key.playerlist", "key.pickItem", "key.command", "key.socialInteractions",
        "key.screenshot", "key.togglePerspective", "key.smoothCamera", "key.fullscreen", "key.spectatorOutlines",
        "key.swapOffhand", "key.saveToolbarActivator", "key.loadToolbarActivator", "key.advancements");

    private RestoreKeys() {
    }

    static boolean isVanilla(KeyMapping m) {
        String n = m.getName();
        return VANILLA.contains(n) || n.startsWith("key.hotbar.");
    }

    /**
     * @return сколько заводских клавиш модов восстановлено (0, если миграция уже была).
     */
    static int apply(Minecraft mc, String ownKeyName) {
        JsonObject flag = PerfJson.read("restore");
        if (flag.has("restored")) return 0;   // миграция была: снятое игроком («Не назначено») при следующих запусках не трогается
        int restored = 0;
        for (KeyMapping m : mc.options.keyMappings) {
            if (isVanilla(m) || m.getName().equals(ownKeyName)) continue;
            if (m.isUnbound() && !m.getDefaultKey().equals(InputConstants.UNKNOWN)) {
                m.setKeyModifierAndCode(m.getDefaultKeyModifier(), m.getDefaultKey());
                restored++;
            }
        }
        if (restored > 0) {
            KeyMapping.resetMapping();
            mc.options.save();
        }
        JsonObject j = new JsonObject();
        j.addProperty("restored", true);
        j.addProperty("restored_keys", restored);
        PerfJson.write("restore", j);
        MmPerf.LOGGER.info("[mm_perf] заводские клавиши модов восстановлены: {}", restored);
        return restored;
    }
}

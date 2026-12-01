package dev.mcmoded.perf;

import com.mojang.blaze3d.platform.InputConstants;
import com.google.gson.JsonObject;
import java.util.Set;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraftforge.client.settings.KeyModifier;

/**
 * Решение владельца (01.12, вместо возврата заводских из 0.3.3/0.3.4): остаются назначенными только
 * ванильные клавиши и клавиши JEI ({@code key.jei.*}), у всех остальных модов назначение сбрасывается
 * на «Не назначено» — нужное игроки назначат сами. Один раз при первом запуске этой версии
 * (флаг {@code config/mm-perf-restore.json}, поле {@code unbound_mods}): назначенные игроком вручную
 * тоже сбрасываются, но только в эту миграцию — после неё ничего не трогается (в 0.3.3 из-за
 * непроверенного флага снятое откатывалось при каждом запуске). Заводские значения у клавиш не
 * перезаписываются — «Сбросить» в «Управлении» возвращает заводские, клавиша мода всегда доступна
 * для назначения заново. Ванильные и JEI не трогаются.
 */
final class ModKeys {
    /** Имена ванильных {@code KeyMapping} 1.20.1 (net.minecraft.client.Options). */
    private static final Set<String> VANILLA = Set.of(
        "key.attack", "key.use", "key.forward", "key.left", "key.back", "key.right", "key.jump", "key.sneak", "key.sprint",
        "key.drop", "key.inventory", "key.chat", "key.playerlist", "key.pickItem", "key.command", "key.socialInteractions",
        "key.screenshot", "key.togglePerspective", "key.smoothCamera", "key.fullscreen", "key.spectatorOutlines",
        "key.swapOffhand", "key.saveToolbarActivator", "key.loadToolbarActivator", "key.advancements");

    private ModKeys() {
    }

    static boolean isVanilla(KeyMapping m) {
        String n = m.getName();
        return VANILLA.contains(n) || n.startsWith("key.hotbar.");
    }

    /** @return сколько клавиш модов сброшено (0, если миграция уже была). */
    static int apply(Minecraft mc, String ownKeyName) {
        JsonObject flag = PerfJson.read("restore");
        if (flag.has("unbound_mods")) return 0;   // миграция была: назначенное игроком после неё не трогается
        int reset = 0;
        for (KeyMapping m : mc.options.keyMappings) {
            if (isVanilla(m) || m.getName().equals(ownKeyName) || m.getName().startsWith("key.jei.")) continue;
            m.setKeyModifierAndCode(KeyModifier.NONE, InputConstants.UNKNOWN);
            reset++;
        }
        if (reset > 0) {
            KeyMapping.resetMapping();
            mc.options.save();
        }
        JsonObject j = new JsonObject();
        j.addProperty("restored", true);          // история: 30.11 возврат заводских (0.3.3/0.3.4)
        j.addProperty("unbound_mods", true);      // 01.12: сброс клавиш модов, кроме JEI
        PerfJson.write("restore", j);
        MmPerf.LOGGER.info("[mm_perf] клавиши модов сброшены (кроме JEI): {}", reset);
        return reset;
    }
}

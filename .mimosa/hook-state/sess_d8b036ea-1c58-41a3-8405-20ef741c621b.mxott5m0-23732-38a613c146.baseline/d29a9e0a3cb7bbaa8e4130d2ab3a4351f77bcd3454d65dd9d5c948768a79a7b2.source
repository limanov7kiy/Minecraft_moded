package dev.mcmoded.perf;

import com.mojang.blaze3d.platform.InputConstants;
import com.google.gson.JsonObject;
import java.util.Set;
import java.util.function.Predicate;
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
 *
 * <p>Исключения (решения владельца 02.12): клавиши пульта Stellar Remote остаются с заводскими
 * значениями, как JEI, и сброшенные ранее возвращаются к заводским один раз — это навыки
 * {@code key.shooting_star_demo.stellar_remote.*} (The Shooting Star и аддоны SA Series /
 * SS-21 Quasar / SX-01 Solar Flare), меню пульта {@code key.rimulib.skill_menu} (заводская H —
 * без него пультом не открыть меню: подсказка мода «Press [%s] to open skill menu») и скип
 * катсцен {@code key.rimulib.cutscenes} (заводская J). Поля {@code stellar_restored},
 * {@code rimulib_menu_restored}, {@code cutscenes_restored}; 0.3.7 искала ошибочное имя
 * {@code key.shooting_star_demo.skill_menu} (это только строка перевода) — ничего не нашла.</p>
 */
final class ModKeys {
    /** Имена ванильных {@code KeyMapping} 1.20.1 (net.minecraft.client.Options). */
    private static final Set<String> VANILLA = Set.of(
        "key.attack", "key.use", "key.forward", "key.left", "key.back", "key.right", "key.jump", "key.sneak", "key.sprint",
        "key.drop", "key.inventory", "key.chat", "key.playerlist", "key.pickItem", "key.command", "key.socialInteractions",
        "key.screenshot", "key.togglePerspective", "key.smoothCamera", "key.fullscreen", "key.spectatorOutlines",
        "key.swapOffhand", "key.saveToolbarActivator", "key.loadToolbarActivator", "key.advancements");

    /** Префикс клавиш навыков пульта Stellar Remote (все аддоны регистрируют в одну категорию). */
    private static final String STELLAR = "key.shooting_star_demo.stellar_remote.";
    /** Клавиши пульта/мода: регистрируются rimulib. Заводские: меню — H (GLFW 72), скип катсцен — J (GLFW 74). */
    private static final String SKILL_MENU = "key.rimulib.skill_menu";
    private static final String CUTSCENES = "key.rimulib.cutscenes";

    private ModKeys() {
    }

    static boolean isVanilla(KeyMapping m) {
        String n = m.getName();
        return VANILLA.contains(n) || n.startsWith("key.hotbar.");
    }

    private static boolean isExcluded(KeyMapping m, String ownKeyName) {
        return isVanilla(m) || m.getName().equals(ownKeyName)
            || m.getName().startsWith("key.jei.") || m.getName().startsWith(STELLAR)
            || m.getName().equals(SKILL_MENU) || m.getName().equals(CUTSCENES);
    }

    /** Разовый возврат заводских значений у клавиш, подошедших под условие (флаг в общем конфиге). */
    private static int restoreOnce(JsonObject flag, String field, Predicate<KeyMapping> match, Minecraft mc) {
        if (flag.has(field)) return 0;
        int restored = 0;
        for (KeyMapping m : mc.options.keyMappings) {
            if (match.test(m) && m.isUnbound() && !m.getDefaultKey().equals(InputConstants.UNKNOWN)) {
                m.setKeyModifierAndCode(m.getDefaultKeyModifier(), m.getDefaultKey());
                restored++;
            }
        }
        if (restored > 0) {
            KeyMapping.resetMapping();
            mc.options.save();
        }
        flag.addProperty(field, true);
        return restored;
    }

    /** @return сколько клавиш модов сброшено (0, если миграция уже была). */
    static int apply(Minecraft mc, String ownKeyName) {
        JsonObject flag = PerfJson.read("restore");

        // 02.12: сброшенные ранее клавиши пульта Stellar Remote и его меню возвращаются к заводским — один раз.
        int returned = 0;
        returned += restoreOnce(flag, "stellar_restored", m -> m.getName().startsWith(STELLAR), mc);
        returned += restoreOnce(flag, "rimulib_menu_restored", m -> m.getName().equals(SKILL_MENU), mc);
        returned += restoreOnce(flag, "cutscenes_restored", m -> m.getName().equals(CUTSCENES), mc);

        // 01.12: сброс клавиш остальных модов — только если ещё не выполнялся.
        int reset = 0;
        if (!flag.has("unbound_mods")) {
            for (KeyMapping m : mc.options.keyMappings) {
                if (isExcluded(m, ownKeyName)) continue;
                m.setKeyModifierAndCode(KeyModifier.NONE, InputConstants.UNKNOWN);
                reset++;
            }
            if (reset > 0) {
                KeyMapping.resetMapping();
                mc.options.save();
            }
            flag.addProperty("restored", true);        // история: 30.11 возврат заводских (0.3.3/0.3.4)
            flag.addProperty("unbound_mods", true);
        }

        PerfJson.write("restore", flag);
        if (returned > 0 || reset > 0) {
            MmPerf.LOGGER.info("[mm_perf] клавиши: пульт Stellar Remote/меню возвращены к заводским ({}), моды сброшены ({})",
                returned, reset);
        }
        return reset;
    }
}

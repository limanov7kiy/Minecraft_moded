package dev.mcmoded.compat;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

/// Свет выстрелов TACZ (TaCZ x Guns Lights Addon) под Starlight.
/// Мод подсовывает светимость пуль в ванильный `BlockLightEngine`, а Starlight заменяет блочный свет своим движком —
/// миксин мода попадает в неиспользуемый класс, и свет не появляется (на странице мода: «не работает со Starlight»).
/// Здесь значения из его реестра (`LightPositionRegistry.getOrMinusOne`) подставляются туда, где их читает Starlight
/// (`BlockStarLightEngine.checkBlock` и `calculateLightValue`). Реестр читается отражением: без самого мода связка молчит.
public final class GunsLightsStarlight {
    private static volatile MethodHandle registry;
    private static boolean resolved;

    private GunsLightsStarlight() {
    }

    /// Свет, который мод держит для этой позиции (0–15), или -1 — мода нет либо позиции в реестре нет.
    public static int emission(long pos) {
        MethodHandle handle = registry;
        if (handle == null) {
            handle = resolve();
            if (handle == null) return -1;
        }
        try {
            return (int) handle.invokeExact(pos);
        } catch (Throwable ignored) {
            return -1;
        }
    }

    private static synchronized MethodHandle resolve() {
        if (!resolved) {
            resolved = true;
            try {
                Class<?> clazz = Class.forName("starlight_lnk.tacz_x_guns_lights_addon.core.LightPositionRegistry");
                registry = MethodHandles.publicLookup().findStatic(clazz, "getOrMinusOne", MethodType.methodType(int.class, long.class));
            } catch (ReflectiveOperationException ignored) {
                // мода нет — связка не нужна
            }
        }
        return registry;
    }
}

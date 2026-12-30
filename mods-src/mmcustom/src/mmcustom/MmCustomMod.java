package mmcustom;

import net.minecraft.world.item.Item;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Точка входа мода mmcustom (mods-src/mmcustom/build.py): данные подклассов и рас лежат в data/ и assets/ jar.
 * Единственный код — регистрация предметов-иконок веток (как в arknights_skills): Origins 1.10 умеет показывать
 * иконку расы только как предмет, поэтому каждая ветка получает предмет mmcustom:&lt;id ветки&gt; с текстурой
 * assets/mmcustom/textures/item/&lt;id ветки&gt;.png (оригинальная иконка ветки Arknights, 64x64).
 * Сборка: см. mods-src/mmcustom/README.md (javac 17 по classpath Forge из стенда); собранный класс — resources/mmcustom/.
 */
@Mod("mmcustom")
public final class MmCustomMod {

    private static final String MODID = "mmcustom";

    /** Идентификаторы веток — по одному на каждую расу-подкласс в data/mmcustom/origins/&lt;id&gt;.json. */
    private static final String[] BRANCH_ICONS = {
        "vanguard_standard_bearer", "vanguard_agent", "vanguard_strategist",
        "guard_centurion", "guard_arts_fighter", "guard_instructor", "guard_swordmaster", "guard_liberator", "guard_reaper",
        "guard_earthshaker", "guard_primal_guard", "guard_mercenary",
        "defender_guardian", "defender_juggernaut", "defender_duelist", "defender_primal_protector",
        "sniper_heavyshooter", "sniper_spreadshooter", "sniper_flinger", "sniper_hunter", "sniper_loopshooter", "sniper_skybreaker",
        "caster_splash", "caster_blast", "caster_chain", "caster_mech_accord", "caster_phalanx", "caster_mystic", "caster_shaper",
        "medic_multi_target", "medic_therapist", "medic_wandering", "medic_incantation", "medic_chain", "medic_watchman",
        "supporter_summoner", "supporter_hexer", "supporter_abjurer", "supporter_artificer", "supporter_ritualist", "supporter_ranger",
        "specialist_ambusher", "specialist_geek", "specialist_merchant", "specialist_trapmaster", "specialist_alchemist", "specialist_skyranger",
    };

    private static final DeferredRegister<Item> ICONS = DeferredRegister.create(ForgeRegistries.ITEMS, MODID);

    public MmCustomMod() {
        for (String id : BRANCH_ICONS) {
            ICONS.register(id, () -> new Item(new Item.Properties()));
        }
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ICONS.register(bus);
    }
}

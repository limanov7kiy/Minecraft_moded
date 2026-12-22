package dev.mcmoded.compat;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;

@Mod(MmCompat.MOD_ID)
public class MmCompat {
    public static final String MOD_ID = "mm_compat";

    public MmCompat(FMLJavaModLoadingContext context) {
        IEventBus modBus = context.getModEventBus();
        SuitOxygen.register();
        MinecraftForge.EVENT_BUS.register(SuitOxygen.class);
        modBus.addListener(EntityCategoryFix::onSetup);
        MissingAttributes.register(modBus);
        RadiationSuitShielding.register();
        modBus.addListener(GasMaskCompat::onSetup);
        MinecraftForge.EVENT_BUS.register(UnboundBorder.class);
        MinecraftForge.EVENT_BUS.register(MinesisGuard.class);
        MinecraftForge.EVENT_BUS.register(MinesisYsmBridge.class);
        YsmLegacyModels.migrate();
        if (FMLEnvironment.dist == Dist.CLIENT) {
            YsmChatGlow.register();
        }
        TextureShrinkPack.register(modBus);
    }
}

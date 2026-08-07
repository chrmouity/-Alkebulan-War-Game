using UnrealBuildTool;

public class Alkebulan_War_Game : ModuleRules
{
	public Alkebulan_War_Game(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"ChaosClothAssetEngine",   // robe simulee de Meyo (Chaos Cloth)
			"EnhancedInput",
			"AIModule",
			"NavigationSystem",
			"EngineCameras", "Niagara"
		});
	}
}

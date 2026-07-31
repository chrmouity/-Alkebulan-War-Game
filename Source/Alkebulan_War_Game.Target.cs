using UnrealBuildTool;
using System.Collections.Generic;

public class Alkebulan_War_GameTarget : TargetRules
{
	public Alkebulan_War_GameTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V6;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Alkebulan_War_Game");
	}
}

using UnrealBuildTool;
using System.Collections.Generic;

public class Alkebulan_War_GameEditorTarget : TargetRules
{
	public Alkebulan_War_GameEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V6;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Alkebulan_War_Game");
	}
}

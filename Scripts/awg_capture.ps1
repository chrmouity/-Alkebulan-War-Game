param(
    [string]$OutDir = ".",
    [string]$Prefix = "cap",
    [int]$Shots = 3
)
# Bring the game window to front, confirm roster (Space), fire the power chain (L),
# then screenshot the window several times. Readability check under multiple moments.
Add-Type @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices;
public class WY {
  public delegate bool EnumProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr lParam);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int cx, int cy, uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  public struct RECT { public int Left, Top, Right, Bottom; }
  public static List<IntPtr> Found = new List<IntPtr>();
  public static uint TargetPid;
  public static bool Cb(IntPtr h, IntPtr l) { uint pid; GetWindowThreadProcessId(h, out pid); if (pid == TargetPid) Found.Add(h); return true; }
}
'@
Add-Type -AssemblyName System.Drawing
$p = Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'NOT RUNNING'; exit 1 }
[WY]::TargetPid = $p.Id
[WY]::EnumWindows([WY+EnumProc]{ param($h,$l) [WY]::Cb($h,$l) }, [IntPtr]::Zero) | Out-Null
$best = $null; $brect = $null
foreach ($h in [WY]::Found) {
  $r = New-Object WY+RECT
  [WY]::GetWindowRect($h, [ref]$r) | Out-Null
  if (($r.Right - $r.Left) -ge 800 -and ($r.Bottom - $r.Top) -ge 500) { $best = $h; $brect = $r }
}
if (-not $best) { Write-Output 'no window'; exit 1 }
[WY]::ShowWindow($best, 9) | Out-Null
[WY]::SetWindowPos($best, [IntPtr](-1), 0, 0, 0, 0, 0x0043) | Out-Null
[WY]::SetForegroundWindow($best) | Out-Null
Start-Sleep -Seconds 2
# confirm roster
[WY]::keybd_event(0x20, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 80
[WY]::keybd_event(0x20, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 4
# build chakra with a physical string, then run the FULL power chain twice so
# the L finisher (the cinematic ultimate) actually fires during the burst
foreach ($k in 0x47,0x47,0x47) {
  [WY]::keybd_event($k, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 70
  [WY]::keybd_event($k, 0, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 350
}
Start-Sleep -Milliseconds 700
foreach ($k in 0x4C,0x4C,0x4C,0x4C,0x4C,0x4C,0x4C,0x4C) {
  [WY]::keybd_event($k, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 70
  [WY]::keybd_event($k, 0, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 480
}
$w = $brect.Right - $brect.Left; $h2 = $brect.Bottom - $brect.Top
$bmp = New-Object System.Drawing.Bitmap($w, $h2)
$g = [System.Drawing.Graphics]::FromImage($bmp)
foreach ($i in 1..$Shots) {
  $g.CopyFromScreen($brect.Left, $brect.Top, 0, 0, (New-Object System.Drawing.Size($w, $h2)))
  $bmp.Save((Join-Path $OutDir ($Prefix + '_' + $i + '.png')), [System.Drawing.Imaging.ImageFormat]::Png)
  Start-Sleep -Milliseconds 800
}
[WY]::SetWindowPos($best, [IntPtr](-2), 0, 0, 0, 0, 0x0043) | Out-Null
Write-Output 'captured'

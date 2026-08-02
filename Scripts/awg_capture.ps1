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
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hWnd, uint msg, UIntPtr wParam, IntPtr lParam);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  // Steal focus legitimately: attach to the current foreground thread first,
  // then real keyboard events reach Enhanced Input like a human keypress.
  public static bool Focus(IntPtr h) {
    IntPtr fg = GetForegroundWindow();
    uint fgTid; GetWindowThreadProcessId(fg, out fgTid);
    uint myTid = GetCurrentThreadId();
    AttachThreadInput(myTid, fgTid, true);
    ShowWindow(h, 9);
    bool ok = SetForegroundWindow(h);
    AttachThreadInput(myTid, fgTid, false);
    System.Threading.Thread.Sleep(250);
    return GetForegroundWindow() == h;
  }
  public static void Key(IntPtr h, byte vk, int downMs) {
    keybd_event(vk, 0, 0, UIntPtr.Zero);
    PostMessage(h, 0x0100, (UIntPtr)vk, IntPtr.Zero);
    System.Threading.Thread.Sleep(downMs);
    keybd_event(vk, 0, 2, UIntPtr.Zero);
    PostMessage(h, 0x0101, (UIntPtr)vk, IntPtr.Zero);
  }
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
# take real focus, then confirm roster with a genuine keystroke
$focused = [WY]::Focus($best)
Write-Output ("focus=" + $focused)
[WY]::Key($best, 0x20, 80)
Start-Sleep -Seconds 4
# build chakra with a physical string, then run the FULL power chain twice so
# the L finisher (the cinematic ultimate) actually fires during the burst
foreach ($k in 0x47,0x47,0x47) { [WY]::Key($best, $k, 70); Start-Sleep -Milliseconds 350 }
Start-Sleep -Milliseconds 700
foreach ($k in 0x4C,0x4C,0x4C,0x4C,0x4C,0x4C,0x4C,0x4C) { [WY]::Key($best, $k, 70); Start-Sleep -Milliseconds 480 }
$w = $brect.Right - $brect.Left; $h2 = $brect.Bottom - $brect.Top
$bmp = New-Object System.Drawing.Bitmap($w, $h2)
$g = [System.Drawing.Graphics]::FromImage($bmp)
foreach ($i in 1..$Shots) {
  # PrintWindow(PW_CLIENTONLY|PW_RENDERFULLCONTENT): captures the window's own
  # pixels even when another app covers it or focus stealing is denied.
  $hdc = $g.GetHdc()
  [WY]::PrintWindow($best, $hdc, 3) | Out-Null
  $g.ReleaseHdc($hdc)
  $bmp.Save((Join-Path $OutDir ($Prefix + '_' + $i + '.png')), [System.Drawing.Imaging.ImageFormat]::Png)
  Start-Sleep -Milliseconds 800
}
[WY]::SetWindowPos($best, [IntPtr](-2), 0, 0, 0, 0, 0x0043) | Out-Null
Write-Output 'captured'

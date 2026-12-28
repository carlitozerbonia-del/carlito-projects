@echo off
set "ADB_BIN=d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\adb.exe"
set "SCRCPY_BIN=d:\samsung a12\work\scrcpy\scrcpy-win64-v5.0.1\scrcpy.exe"
"%ADB_BIN%" shell "settings put global enable_freeform_support 1; settings put global force_resizable_activities 1; settings put global enable_non_resizable_multi_window 1; settings put global force_desktop_mode_on_external_displays 1; settings put global override_desktop_experience_features 1; appops set com.carlito.desktop SYSTEM_ALERT_WINDOW allow"
start /b cmd /c "timeout /t 6 /nobreak >nul & "%ADB_BIN%" shell am start-foreground-service -n com.carlito.desktop/.WindowControlService >nul 2>&1"
"%SCRCPY_BIN%" --new-display=1920x1080/180 --mouse=uhid --keyboard=uhid --display-ime-policy=local --window-title="Google Desktop" --fullscreen
if errorlevel 1 pause
"%ADB_BIN%" shell "dumpsys activity service com.android.systemui/.SystemUIService WMShell desktopmode removeAllDesks > /dev/null 2>&1; am force-stop com.carlito.desktop"

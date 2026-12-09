"""Add the opt-in Pixel 9a preset to a decoded ZMOD Experimental_5 launcher.
No game assets are read or copied. Rebuild only classes2.dex from these edits.
"""
import argparse
import json
from pathlib import Path

ACTIVITY = "Lcom/libertyrecomp/LauncherActivity;"
SETTING = "Lcom/libertyrecomp/LauncherActivity$GraphicsSetting;"
SELECTOR = "Lcom/libertyrecomp/LauncherActivity$Selector;"
CLICK = "Lcom/libertyrecomp/Pixel9aPresetClick;"
PROFILE = {
    "gta4_output_height_cap": "720",
    "gta4_native_upscaler": "native",
    "gta4_frame_limit": "30",
    "gta4_reflection_aa": "off",
    "gta4_fps_guard": "2",
    "android_thermal_guard": "true",
}

def insert_once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError("Unexpected launcher bytecode; expected exactly one: " + anchor)
    return source.replace(anchor, replacement)

def patch(directory):
    launcher = directory / "LauncherActivity.smali"
    listener = directory / "Pixel9aPresetClick.smali"
    source = launcher.read_text(encoding="utf-8")
    if listener.exists() or "applyPixel9aPreset()V" in source:
        raise ValueError("Pixel 9a preset is already present")
    if '"gta4_fps_guard"' in source:
        raise ValueError("Launcher already exposes the reflection guard")
    for key in PROFILE.keys() - {"gta4_fps_guard"}:
        if json.dumps(key) not in source:
            raise ValueError("Launcher does not expose " + key)

    store = f"    sput-object v2, {ACTIVITY}->GRAPHICS_SETTINGS:[{SETTING}"
    source = insert_once(source, store,
        f"    invoke-static {{v2}}, {ACTIVITY}->withPixelReflectionSetting([{SETTING})[{SETTING}\n"
        "    move-result-object v2\n\n" + store)
    heading = "    .line 729\n    sget v3, Lcom/libertyrecomp/R$color;->picker_muted:I"
    source = insert_once(source, heading,
        f"    invoke-direct {{v0, v1}}, {ACTIVITY}->addPixel9aPresetButton(Landroid/widget/LinearLayout;)V\n\n"
        + heading)

    methods = f"""

.method private static withPixelReflectionSetting([{SETTING})[{SETTING}
    .locals 7
    array-length v6, p0
    add-int/lit8 v0, v6, 0x1
    invoke-static {{p0, v0}}, Ljava/util/Arrays;->copyOf([Ljava/lang/Object;I)[Ljava/lang/Object;
    move-result-object v0
    check-cast v0, [{SETTING}
    new-instance v1, {SETTING}
    const-string v2, "Reflection frame guard"
    const-string v3, "Refresh environment reflections every other frame when below 30 FPS."
    const-string v4, "gta4_fps_guard"
    filled-new-array {{v4}}, [Ljava/lang/String;
    move-result-object v4
    const-string v5, "Default"
    const-string v6, "Off"
    const-string p0, "On"
    filled-new-array {{v5, v6, p0}}, [Ljava/lang/String;
    move-result-object v5
    const-string v6, "0"
    const-string p0, "2"
    filled-new-array {{v6, p0}}, [Ljava/lang/String;
    move-result-object v6
    invoke-direct/range {{v1 .. v6}}, {SETTING}-><init>(Ljava/lang/String;Ljava/lang/String;[Ljava/lang/String;[Ljava/lang/String;[Ljava/lang/String;)V
    array-length v2, v0
    add-int/lit8 v2, v2, -0x1
    aput-object v1, v0, v2
    return-object v0
.end method

.method private addPixel9aPresetButton(Landroid/widget/LinearLayout;)V
    .locals 3
    const-string v0, "Pixel 9a - Stable 30"
    const/4 v1, 0x0
    invoke-direct {{p0, v0, v1}}, {ACTIVITY}->button(Ljava/lang/String;Z)Landroid/widget/Button;
    move-result-object v0
    new-instance v1, {CLICK}
    invoke-direct {{v1, p0}}, {CLICK}-><init>({ACTIVITY})V
    invoke-virtual {{v0, v1}}, Landroid/widget/Button;->setOnClickListener(Landroid/view/View$OnClickListener;)V
    const/16 v1, 0xa
    invoke-direct {{p0, v1}}, {ACTIVITY}->dp(I)I
    move-result v1
    invoke-direct {{p0, v1}}, {ACTIVITY}->matchWrap(I)Landroid/widget/LinearLayout$LayoutParams;
    move-result-object v2
    invoke-virtual {{p1, v0, v2}}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V
    return-void
.end method

.method applyPixel9aPreset()V
    .locals 2
"""
    for key, value in PROFILE.items():
        methods += (f"    const-string v0, {json.dumps(key)}\n"
                    f"    const-string v1, {json.dumps(value)}\n"
                    f"    invoke-direct {{p0, v0, v1}}, {ACTIVITY}->selectPixelPresetValue(Ljava/lang/String;Ljava/lang/String;)V\n")
    methods += f"""
    invoke-direct {{p0}}, {ACTIVITY}->markSettingsChanged()V
    const-string v0, "Pixel 9a preset selected. Press Save changes, then Play."
    invoke-direct {{p0, v0}}, {ACTIVITY}->toast(Ljava/lang/String;)V
    return-void
.end method

.method private selectPixelPresetValue(Ljava/lang/String;Ljava/lang/String;)V
    .locals 8
    sget-object v0, {ACTIVITY}->GRAPHICS_SETTINGS:[{SETTING}
    const/4 v1, 0x0
    array-length v2, v0
    :settings
    if-ge v1, v2, :done
    aget-object v3, v0, v1
    iget-object v4, v3, {SETTING}->cvars:[Ljava/lang/String;
    const/4 v5, 0x0
    aget-object v4, v4, v5
    invoke-virtual {{p1, v4}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v4
    if-eqz v4, :next_setting
    iget-object v4, v3, {SETTING}->values:[Ljava/lang/String;
    array-length v6, v4
    :values
    if-ge v5, v6, :done
    aget-object v7, v4, v5
    invoke-virtual {{p2, v7}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v7
    if-nez v7, :store
    add-int/lit8 v5, v5, 0x1
    goto :values
    :store
    add-int/lit8 v5, v5, 0x1
    iget-object v4, p0, {ACTIVITY}->mGraphicsSpinners:[{SELECTOR}
    aget-object v4, v4, v1
    if-eqz v4, :done
    const/4 v6, 0x0
    invoke-virtual {{v4, v5, v6}}, {SELECTOR}->setSelection(IZ)V
    iget-object v4, p0, {ACTIVITY}->mGraphicsPositions:[I
    aput v5, v4, v1
    return-void
    :next_setting
    add-int/lit8 v1, v1, 0x1
    goto :settings
    :done
    return-void
.end method
"""
    listener_code = f""".class final {CLICK}
.super Ljava/lang/Object;
.implements Landroid/view/View$OnClickListener;

.field private final activity:{ACTIVITY}

.method constructor <init>({ACTIVITY})V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {CLICK}->activity:{ACTIVITY}
    return-void
.end method

.method public onClick(Landroid/view/View;)V
    .locals 1
    iget-object v0, p0, {CLICK}->activity:{ACTIVITY}
    invoke-virtual {{v0}}, {ACTIVITY}->applyPixel9aPreset()V
    return-void
.end method
"""
    launcher.write_text(source + methods, encoding="utf-8")
    listener.write_text(listener_code, encoding="utf-8")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher_directory", type=Path)
    patch(parser.parse_args().launcher_directory)

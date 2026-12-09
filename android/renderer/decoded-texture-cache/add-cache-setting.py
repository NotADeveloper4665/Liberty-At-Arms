from pathlib import Path
import re

p=Path('decoded/smali_classes2/com/libertyrecomp/LauncherActivity.smali')
s=p.read_text()
act='Lcom/libertyrecomp/LauncherActivity;'
arr='[Lcom/libertyrecomp/LauncherActivity$GraphicsSetting;'
anchor=f'    sput-object v2, {act}->GRAPHICS_SETTINGS:{arr}'
assert s.count(anchor)==1 and 'withDecodedTextureCacheSetting' not in s
s=s.replace(anchor, f'    invoke-static {{v2}}, {act}->withDecodedTextureCacheSetting({arr}){arr}\n    move-result-object v2\n\n'+anchor)
m=re.search(r'^\.method private static withPixelReflectionSetting\(.*?^\.end method$',s,re.M|re.S)
assert m
method=m.group()
for old,new in [('withPixelReflectionSetting','withDecodedTextureCacheSetting'),
                ('Reflection frame guard','Decoded texture cache'),
                ('Refresh environment reflections every other frame when below 30 FPS.',
                 'Experimental RAM cache for Xbox texture decoding. Takes effect on the next launch.'),
                ('gta4_fps_guard','gta4_native_decoded_texture_cache'),
                ('"0"','"false"'), ('"2"','"true"')]:
    assert method.count(old)==1,(old,method)
    method=method.replace(old,new)
tab_anchor = '.method private static graphicsTab(Lcom/libertyrecomp/LauncherActivity$GraphicsSetting;)I\n    .locals 5\n    .param p0, "setting"    # Lcom/libertyrecomp/LauncherActivity$GraphicsSetting;'
assert s.count(tab_anchor) == 1
s=s.replace(tab_anchor,tab_anchor+"""
    iget-object v0, p0, Lcom/libertyrecomp/LauncherActivity$GraphicsSetting;->cvars:[Ljava/lang/String;
    const/4 v1, 0x0
    aget-object v0, v0, v1
    const-string v2, "gta4_native_decoded_texture_cache"
    invoke-virtual {v2, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    if-eqz v0, :continue_existing_tabs
    const/4 v0, 0x1
    return v0
    :continue_existing_tabs
""")
p.write_text(s+'\n'+method+'\n')

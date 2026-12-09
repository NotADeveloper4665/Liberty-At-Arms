from pathlib import Path
base=Path('decoded/smali_classes2/com/libertyrecomp')
def edit(f, pairs):
    p=base/f
    s=p.read_text()
    for old,new in pairs:
        assert s.count(old)==1, (f,old)
        s=s.replace(old,new,1)
    p.write_text(s)
bridge='Lcom/libertyrecomp/DriverBridge;'
opt='Lcom/libertyrecomp/CustomVulkanOption;'
edit('DriverBridge.smali',[
    ('.method private static customLibrary(', '.method static customLibrary('),
    ('.method private static prepareCustom(', '.method static prepareCustom('),
    ('    const-string v0, "zmod_system_probe"', f'''    invoke-static {{p0, p1}}, {opt}->initialize(Landroid/content/Context;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v0
    if-nez v0, :store_selected_status

    const-string v0, "zmod_system_probe"'''),
    (f'    sput-object v0, {bridge}->sStatus:Ljava/lang/String;',f'    :store_selected_status\n    sput-object v0, {bridge}->sStatus:Ljava/lang/String;'),
    ('.method static native nativeInit(','.method static native nativeCustomInit(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZ)Ljava/lang/String;\n.end method\n\n.method static native nativeInit(')
])
save='    invoke-virtual {v0}, Ljava/io/OutputStream;->close()V\n    :try_end_2'
p=base/'LauncherActivity.smali'
s=p.read_text()
start=s.index('.method private writeDriverMode(')
end=s.index('.end method',start)
segment=s[start:end]
assert segment.count(save)==1
s=s[:start]+segment.replace(save,save+f'\n    invoke-static {{p0, p1}}, {opt}->recordChoice(Landroid/content/Context;Ljava/lang/String;)V',1)+s[end:]
marker='    invoke-static {p0, v0}, Lcom/libertyrecomp/SwappyOption;->prepareLaunch(Landroid/app/Activity;Landroid/content/Intent;)V'
assert s.count(marker)==1
s=s.replace(marker,marker+f'\n    invoke-static {{p0, v0}}, {opt}->prepareLaunch(Landroid/content/Context;Landroid/content/Intent;)V',1)
s=s.replace('Turnip packages for AdrenoTools (a zip with a .so and meta.json) work here. The game needs Vulkan 1.1 or newer; if a driver cannot start, the game falls back to the device\'s own driver.',
    'System uses the Android driver. Imported driver ZIPs are experimental. After updating, reselect your ZIP to try it. If it fails, select System and relaunch.')
p.write_text(s)

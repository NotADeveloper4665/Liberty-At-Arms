from pathlib import Path
base=Path('decoded/smali_classes2/com/libertyrecomp')
helper='Lcom/libertyrecomp/DebugDriverOption;'
for fn, entries in {
    'LauncherActivity.smali':[
        ('    invoke-static {v0, v1}, Lcom/libertyrecomp/SwappyOption;->add(Landroid/app/Activity;Landroid/widget/LinearLayout;)V',
         f'    invoke-static {{v0, v1}}, {helper}->add(Landroid/app/Activity;Landroid/widget/LinearLayout;)V'),
        ('    invoke-static {p0, v0}, Lcom/libertyrecomp/CustomVulkanOption;->prepareLaunch(Landroid/content/Context;Landroid/content/Intent;)V',
         f'    invoke-static {{p0, v0}}, {helper}->prepareLaunch(Landroid/content/Context;Landroid/content/Intent;)V')],
    'LibertyActivity.smali':[
        ('    invoke-static {p0}, Lcom/libertyrecomp/SwappyOption;->apply(Landroid/app/Activity;)V',
         f'    invoke-static {{p0}}, {helper}->apply(Landroid/app/Activity;)V')]
}.items():
    path=base/fn
    data=path.read_text()
    for anchor, call in entries:
        assert data.count(anchor)==1,(fn,anchor)
        data=data.replace(anchor,anchor+'\n'+call)
    if fn=='LibertyActivity.smali':
        assert 'showDriverDebug(' not in data
        data+=f'''
.method public final showDriverDebug(Ljava/lang/String;)V
    .locals 0
    invoke-static {{p0, p1}}, {helper}->show(Landroid/app/Activity;Ljava/lang/String;)V
    return-void
.end method
'''
    path.write_text(data)

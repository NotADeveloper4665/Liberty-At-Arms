from pathlib import Path

base=Path("decoded/smali_classes2/com/libertyrecomp")
l="Lcom/libertyrecomp/LauncherActivity;"
g="Lcom/libertyrecomp/LibertyActivity;"
h="Lcom/libertyrecomp/DriverRecovery;"

def insert(data, anchor, call, before=False):
    assert data.count(anchor)==1,anchor
    return data.replace(anchor, call + "\n" + anchor if before else anchor + "\n" + call, 1)

p=base/"LauncherActivity.smali"
s=p.read_text()
s=insert(s,"    .line 410\n    new-instance v2, Landroid/widget/TextView;",f"    invoke-static {{p0, v0}}, {h}->add({l}Landroid/widget/LinearLayout;)V",True)
s=insert(s,"    .line 595\n    return-void\n.end method",f"    invoke-static {{p0}}, {h}->refresh({l})V",True)
s=insert(s,"    .line 1511\n    return-void",f"    invoke-static {{p0}}, {h}->refresh({l})V",True)
reimport="    invoke-direct {p0, p1}, Lcom/libertyrecomp/LauncherActivity;->writeDriverMode(Ljava/lang/String;)V\n\n    .line 1627"
s=insert(s,reimport,f"    invoke-static {{p0}}, {h}->resetImportedSelection(Landroid/content/Context;)V",True)
s=insert(s,"    .line 1539\n    return-void",f"    invoke-static {{p0}}, {h}->refresh({l})V",True)
s=insert(s,"    invoke-static {p0, v0}, Lcom/libertyrecomp/DebugDriverOption;->prepareLaunch(Landroid/content/Context;Landroid/content/Intent;)V",f"    invoke-static {{p0, v0}}, {h}->prepare({l}Landroid/content/Intent;)V")
s+=f"""
.method final currentDriverModeForRecovery()Ljava/lang/String;
    .locals 1
    invoke-direct {{p0}}, {l}->currentDriverMode()Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method

.method final useSystemVulkanForRecovery()V
    .locals 2
    const-string v0, "system"
    invoke-direct {{p0, v0}}, {l}->writeDriverMode(Ljava/lang/String;)V
    invoke-direct {{p0}}, {l}->refreshDrivers()V
    invoke-direct {{p0}}, {l}->refreshStatus()V
    invoke-direct {{p0}}, {l}->currentDriverMode()Ljava/lang/String;
    move-result-object v1
    invoke-virtual {{v0, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-eqz v1, :done
    const/4 v0, 0x0
    invoke-direct {{p0, v0}}, {l}->play(Z)V
    :done
    return-void
.end method
"""
p.write_text(s)
p=base/"LibertyActivity.smali"
s=p.read_text()
s=insert(s,f"    invoke-direct {{p0, v0, v1}}, {g}->writeLaunchReport(Ljava/lang/String;Ljava/lang/String;)V",f"    invoke-static {{p0, v0, v1}}, {h}->probeResult(Landroid/app/Activity;Ljava/lang/String;Ljava/lang/String;)V")
p.write_text(s)

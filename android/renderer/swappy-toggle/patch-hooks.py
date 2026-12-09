from pathlib import Path
root = Path('smali-build/smali_classes2/com/libertyrecomp')
hooks = {
    'LauncherActivity.smali': [
        ('    invoke-direct {v0, v1}, Lcom/libertyrecomp/LauncherActivity;->addPixel9aPresetButton(Landroid/widget/LinearLayout;)V',
         '    invoke-static {v0, v1}, Lcom/libertyrecomp/SwappyOption;->add(Landroid/app/Activity;Landroid/widget/LinearLayout;)V', False),
        ('    .line 1947\n    invoke-virtual {p0, v0}, Lcom/libertyrecomp/LauncherActivity;->startActivity(Landroid/content/Intent;)V',
         '    invoke-static {p0, v0}, Lcom/libertyrecomp/SwappyOption;->prepareLaunch(Landroid/app/Activity;Landroid/content/Intent;)V', True)],
    'LibertyActivity.smali': [
        ('    invoke-static {v4}, Lcom/libertyrecomp/LibertyActivity;->applyEnvironmentFile(Ljava/io/File;)V',
         '    invoke-static {p0}, Lcom/libertyrecomp/SwappyOption;->apply(Landroid/app/Activity;)V', False)]
}
for name, replacements in hooks.items():
    path = root / name
    data = path.read_text()
    for anchor, code, before in replacements:
        assert data.count(anchor) == 1, (name, anchor)
        data = data.replace(anchor, code + "\n\n" + anchor if before else anchor + "\n\n" + code)
    path.write_text(data)

"""Add the memorial under the launcher credits in the decoded Debug driver APK."""
from pathlib import Path
import json

NAMES = (
    "Jeremy Blake",
    "Gordon Hall",
    "Walter Houser",
    "Oni Faida Lampley",
    'Terry "Seeborn" Marshall',
    "Patrice O'Neal",
    "Anthony J. Ribustello",
)
path = Path("decoded/smali_classes2/com/libertyrecomp/LauncherActivity.smali")
source = path.read_text(encoding="utf-8")
anchor = "    .line 459\n    return-object v0\n.end method"
assert source.count(anchor) == 1 and "addMemorial(" not in source
source = source.replace(anchor,
    "    invoke-direct {p0, v0}, Lcom/libertyrecomp/LauncherActivity;->addMemorial(Landroid/widget/LinearLayout;)V\n\n"
    + anchor, 1)
body = json.dumps("\n".join(NAMES))
source += f'''
.method private addMemorial(Landroid/widget/LinearLayout;)V
    .locals 5

    const-string v0, "IN LOVING MEMORY"
    const/16 v1, 0xc
    sget v2, Lcom/libertyrecomp/R$color;->picker_text:I
    invoke-direct {{p0, v0, v1, v2}}, Lcom/libertyrecomp/LauncherActivity;->text(Ljava/lang/String;II)Landroid/widget/TextView;
    move-result-object v0
    const/16 v3, 0x11
    invoke-virtual {{v0, v3}}, Landroid/widget/TextView;->setGravity(I)V
    const/4 v4, 0x1
    invoke-virtual {{v0, v4}}, Landroid/widget/TextView;->setAccessibilityHeading(Z)V
    const/16 v4, 0x14
    invoke-direct {{p0, v4}}, Lcom/libertyrecomp/LauncherActivity;->dp(I)I
    move-result v4
    invoke-direct {{p0, v4}}, Lcom/libertyrecomp/LauncherActivity;->matchWrap(I)Landroid/widget/LinearLayout$LayoutParams;
    move-result-object v4
    invoke-virtual {{p1, v0, v4}}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    const-string v0, {body}
    const/16 v1, 0xd
    sget v2, Lcom/libertyrecomp/R$color;->picker_muted:I
    invoke-direct {{p0, v0, v1, v2}}, Lcom/libertyrecomp/LauncherActivity;->text(Ljava/lang/String;II)Landroid/widget/TextView;
    move-result-object v0
    invoke-virtual {{v0, v3}}, Landroid/widget/TextView;->setGravity(I)V
    const/4 v1, 0x0
    invoke-virtual {{v0, v1}}, Landroid/widget/TextView;->setSingleLine(Z)V
    const/16 v4, 0x8
    invoke-direct {{p0, v4}}, Lcom/libertyrecomp/LauncherActivity;->dp(I)I
    move-result v4
    invoke-direct {{p0, v4}}, Lcom/libertyrecomp/LauncherActivity;->matchWrap(I)Landroid/widget/LinearLayout$LayoutParams;
    move-result-object v4
    invoke-virtual {{p1, v0, v4}}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V
    return-void
.end method
'''
path.write_text(source,encoding="utf-8")

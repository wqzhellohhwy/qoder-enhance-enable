# -*- coding: utf-8 -*-
"""回滚后独立验证：compact/enhance 原始恢复 + 专家团保留 + 语法。"""
import sys, subprocess

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

JS = r"C:\Program Files\Qoder\resources\app\out\lingma\agents-window\agents-window.desktop.main.js"
d = open(JS, encoding="utf-8", errors="replace").read()

checks = {
    # compact 原始（应恢复）
    "compact 原始 iDa(40门槛)": d.count("s||t<iDa,[t,s])"),
    "compact 原始 oyu": d.count("s||t<oyu,[t,s])"),
    "compact 原始 kHu": d.count("s||t<kHu,[t,s])"),
    # enhance 原始（应恢复）
    "enhance 原始 <3字符": d.count("trim().length<3"),
    "enhance 原始 >1000字符 z5p": d.count("e.length>z5p,[e])"),
    "enhance 原始 if(SHOW_MODEL_SELECTOR)": d.count("let G;if(Gi[Ui.SHOW_MODEL_SELECTOR])"),
    "enhance 原始 无extra.customModel": d.count("params:{sessionId:d,questionText:e,references:K,...G?{_meta:G}:{}}}})"),
    "enhance 原始 无P-E": d.count("try{/* P-E start */"),
    # 专家团（应保留）
    "专家团 P1 保留": d.count("_isCustomModelExists(e){return!!uie(e)}"),
    "专家团 P2 保留": d.count('r===pn.EXPERTS?(this._availableModelConfigs.get(r)||[]).concat('),
    "专家团 P4 保留": d.count("re=(0,yl.useMemo)(()=>!1,[Q.userPlan,Q.userInfo,c])"),
}
for name, n in checks.items():
    status = "OK" if ((("原始" in name or "P-E" in name) and n == 0) or ("保留" in name and n >= 1)) else "??"
    print(f"{status}  {name}: {n}")

r = subprocess.run(["node", "--check", JS], capture_output=True, text=True)
print("node --check:", "通过" if r.returncode == 0 else "失败 " + r.stderr[:200])

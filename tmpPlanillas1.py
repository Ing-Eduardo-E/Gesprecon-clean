import pathlib, subprocess
result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/pages/PlanillasPage.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
# Show lines around key areas
for i in range(40, 60): print(f"{i:4d}: {lines[i].rstrip()[:80]}")
print("---")
for i in range(180, 220): print(f"{i:4d}: {lines[i].rstrip()[:80]}")
print("---")
for i in range(310, 330): print(f"{i:4d}: {lines[i].rstrip()[:80]}")

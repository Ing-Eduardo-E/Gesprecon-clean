import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)

# Check if React is imported
print("=== LINES 0-15 (ver React import) ===")
print("".join(lines[0:15]))
print("\n=== GrupoRow props (231-260) ===")
print("".join(lines[231:290]))
print("\n=== EICEGrid props (470-545) ===")
print("".join(lines[470:546]))

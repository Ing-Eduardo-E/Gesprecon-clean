import subprocess, pathlib

dest = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\EmpleadoDetailView.tsx")

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/EmpleadoManagementPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
orig = result.stdout.splitlines(keepends=True)
print(f"Total lines in git: {len(orig)}")
print(f"Line 421 (1-idx): {orig[421].rstrip()}")
print(f"Line 422 (1-idx): {orig[422].rstrip()}")
print(f"Line 423 (1-idx): {orig[423].rstrip()}")

# Component section starts at 0-indexed 422 = 1-indexed 423
# Exclude last line "export default EmpleadoManagementPage;\n"
body_lines = orig[422:-1]

hdr = (
    "import React, { useState, useEffect } from 'react';\n"
    "import api from '@/services/api';\n"
    "import { Button } from '@/components/ui/button';\n"
    "import { Badge } from '@/components/ui/badge';\n"
    "import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';\n"
    "import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';\n"
    "import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';\n"
    "import { Download, Loader2 } from 'lucide-react';\n"
    "import type { EmpleadoListItem } from '../types/empleado.types';\n"
    "\n"
)

content = hdr + "".join(body_lines) + "\nexport { EmpleadoDetailView };\n"
dest.write_text(content, encoding='utf-8')
lines_written = len(content.splitlines())
print(f"EDV written: {lines_written} lines")
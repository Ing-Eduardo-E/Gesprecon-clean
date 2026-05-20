import pathlib
src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\EmpleadoManagementPage.tsx")
dest = src.parent / "EmpleadoDetailView.tsx"
orig = src.read_text(encoding="utf-8").splitlines(keepends=True)
body = "".join(orig[428:])
hdr = "import React, { useState, useEffect } from 'react';\nimport { empleadoService } from '../services';\nimport api from '@/services/api';\nimport { Button } from '@/components/ui/button';\nimport { Badge } from '@/components/ui/badge';\nimport { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';\nimport { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';\nimport { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';\nimport { Loader2 } from 'lucide-react';\nimport type { EmpleadoListItem } from '../types/empleado.types';\n\n"
dest.write_text(hdr + body, encoding="utf-8")
trim = "".join(orig[:428]) + "\nimport { EmpleadoDetailView } from './EmpleadoDetailView';\n"
src.write_text(trim, encoding="utf-8")
print("EDV:", len(dest.read_text().splitlines()), "lines")
print("EMP:", len(src.read_text().splitlines()), "lines")
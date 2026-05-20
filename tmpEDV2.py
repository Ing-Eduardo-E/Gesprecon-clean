import pathlib
src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\EmpleadoManagementPage.tsx")
dest = src.parent / "EmpleadoDetailView.tsx"
orig = src.read_text(encoding="utf-8").splitlines(keepends=True)
body = "".join(orig[428:])
imports = [
"import React, { useState, useEffect } from 
'react';
",
"import { empleadoService } from 
'../services';
",
"import api from 
'@/services/api';
",
"import { Button } from 
'@/components/ui/button';
",
"import { Badge } from 
'@/components/ui/badge';
",
"import { Card, CardContent, CardHeader, CardTitle } from 
'@/components/ui/card';
",
"import { Tabs, TabsContent, TabsList, TabsTrigger } from 
'@/components/ui/tabs';
",
"import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from 
'@/components/ui/table';
",
"import { Loader2 } from 
'lucide-react';
",
"import type { EmpleadoListItem } from 
'../types/empleado.types';
",
"",
]
dest.write_text("\n".join(imports) + "\n" + body, encoding="utf-8")
# Trim source file: keep only lines 1-428 + import
trim = "".join(orig[:428]) + "\nimport { EmpleadoDetailView } from 
'./EmpleadoDetailView';
\n"
src.write_text(trim, encoding="utf-8")
print("EDV:", len(dest.read_text().splitlines()), "lines")
print("EMP:", len(src.read_text().splitlines()), "lines")

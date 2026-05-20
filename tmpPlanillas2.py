import pathlib, subprocess

BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC  = BASE / "PlanillasPage.tsx"
HLP  = BASE / "PlanillasHelpers.tsx"

result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/pages/PlanillasPage.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git: {len(lines)} lines")

# Known: types/helpers 51-316, main comp 317-785, export 786
types_start=51; comp_start=317; last_line=787

# ─── HELPERS FILE ────────────────────────────────────────────────────────────
HLP_HEADER = """\
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { CheckCircle, Clock, AlertCircle, DollarSign, Users } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import { Skeleton } from '@/components/ui/skeleton';
import api from '@/services/api';

"""

types_text = "".join(lines[types_start:comp_start])
# Add exports
for old, new in [
    ("interface SimulacionRetroactivo {", "export interface SimulacionRetroactivo {"),
    ("const ESTADO_CONFIG", "export const ESTADO_CONFIG"),
    ("const EstadoBadge:", "export const EstadoBadge:"),
    ("interface DetalleModalProps {", "export interface DetalleModalProps {"),
    ("const DetalleModal:", "export const DetalleModal:"),
]:
    types_text = types_text.replace(old, new, 1)

helpers_content = HLP_HEADER + types_text
HLP.write_text(helpers_content, encoding="utf-8")
print(f"Helpers: {helpers_content.count(chr(10))} lines")

# ─── MAIN FILE ──────────────────────────────────────────────────────────────
# Compact imports: lines 0..types_start
# Replace multi-line import blocks with single-line versions

MAIN_IMPORTS = """\
import React, { useState, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FileSpreadsheet, Search, Filter, CheckCircle, DollarSign, Users, RefreshCw, Eye, ThumbsUp, Zap, ChevronDown, ChevronUp, Download, AlertCircle, Clock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { useToast } from '@/hooks/use-toast';
import api from '@/services/api';
import {
  type SimulacionRetroactivo,
  ESTADO_CONFIG,
  EstadoBadge,
  DetalleModal,
} from './PlanillasHelpers';

"""

# Main component: comp_start to end
main_comp = "".join(lines[comp_start:])

main_content = MAIN_IMPORTS + main_comp
SRC.write_text(main_content, encoding="utf-8")
print(f"Main: {main_content.count(chr(10))} lines")

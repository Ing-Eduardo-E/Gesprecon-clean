import pathlib

src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\ConfiguracionNominaPage.tsx")
lines = src.read_text(encoding="utf-8").splitlines(keepends=True)
base = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")

# ------------------------------------------------------------------ helpers
helpers_imports = '''import React from 'react';
import {
  Building2, User, Phone, Mail, MapPin, ShieldCheck, FileText,
} from 'lucide-react';

'''
# lines 54-76 = ConfiguracionNomina interface (0-indexed: 53-75)
# lines 81-97 = formatMoney + formatPct (0-indexed: 80-96)
# lines 102-119 = FieldRow (0-indexed: 101-118)
helpers_body = "".join(lines[53:76]) + "\n" + "".join(lines[80:97]) + "\n" + "".join(lines[101:120])
helpers_out = helpers_imports + helpers_body
(base / "ConfiguracionNominaHelpers.tsx").write_text(helpers_out, encoding="utf-8")
print("helpers:", len(helpers_out.splitlines()), "lines")

# ------------------------------------------------------------------ ConfiguracionTab
ctab_imports = '''import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Save, Building2, Calendar, DollarSign, AlertCircle,
  Edit, X, Info, User, Phone, Mail, MapPin, ShieldCheck, FileText, ToggleLeft,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import api from '@/services/api';
import { FieldRow, ConfiguracionNomina } from './ConfiguracionNominaHelpers';

'''
# lines 121-567 = ConfiguracionTab component (0-indexed: 120-566)
ctab_body = "".join(lines[120:567])
ctab_out = ctab_imports + ctab_body + "\nexport { ConfiguracionTab };\n"
(base / "ConfiguracionTab.tsx").write_text(ctab_out, encoding="utf-8")
print("ctab:", len(ctab_out.splitlines()), "lines")

# ------------------------------------------------------------------ ParametrosLegalesTab
ptab_imports = '''import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Save, DollarSign, Percent, AlertCircle, CheckCircle,
  Edit, X, Info, Calendar,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import { toast } from 'sonner';
import api from '@/services/api';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import type { ParametrosAnuales } from '../types';
import { formatMoney, formatPct, FieldRow } from './ConfiguracionNominaHelpers';

'''
# lines 568-1106 = ParametrosLegalesTab (0-indexed: 567-1105)
ptab_body = "".join(lines[567:1106])
ptab_out = ptab_imports + ptab_body + "\nexport { ParametrosLegalesTab };\n"
(base / "ParametrosLegalesTab.tsx").write_text(ptab_out, encoding="utf-8")
print("ptab:", len(ptab_out.splitlines()), "lines")

print("Done!")

import pathlib

src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\ConfiguracionNominaPage.tsx")
lines = src.read_text(encoding="utf-8").splitlines(keepends=True)

# Keep original lines 1107-1188 (main component, 0-indexed: 1106-1187)
main_body = "".join(lines[1106:])

new_imports = """import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Settings, RefreshCw, Info, Calendar } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import api from '@/services/api';
import { ConfiguracionTab } from './ConfiguracionTab';
import { ParametrosLegalesTab } from './ParametrosLegalesTab';

"""

result = new_imports + main_body
src.write_text(result, encoding="utf-8")
print("ConfiguracionNominaPage.tsx:", len(result.splitlines()), "lines")

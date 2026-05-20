import pathlib
src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\EmpleadoManagementPage.tsx")
dest = src.parent / "EmpleadoDetailView.tsx"
orig = src.read_text(encoding="utf-8").splitlines(keepends=True)
# Lines 429-689 (0-indexed: 428-688) = EmpleadoDetailViewProps + EmpleadoDetailView
body = "".join(orig[428:])
hdr = 'import React, { useState, useEffect } from '"react"';

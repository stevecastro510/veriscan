
## Panel de administrador (web, desde el PC)
1. Regístrate normalmente en la app con tu correo.
2. En `backend`, con el venv activo: `python make_admin.py tu_correo@ejemplo.com`
3. Con el backend corriendo, abre en el navegador `http://localhost:8000/admin` e ingresa con esa cuenta.
   Desde otro PC de la red: `http://IP_DEL_PC:8000/admin`.

## Entrenar el modelo
1. Pon fotos en `backend/data/original/` y `backend/data/replica/` (admite subcarpetas).
2. `python train.py 10` (10 epochs; imprime el acierto en validación).
3. Reinicia el backend: usa `models/veriscan.pt` y el aviso de modo demo desaparece.

## Panel de administrador: accesos y registros
- La tabla nueva `acceso` se crea sola al iniciar el backend (no hace falta borrar `veriscan.db`).
- Guarda cada **registro**, **ingreso** e **ingreso fallido** (correo, fecha e IP).
- El panel (`/admin`) muestra ingresos de hoy, perfiles registrados por día y por tipo, la lista de últimos accesos y el último acceso de cada usuario.
- Solo entra una cuenta de tipo Admin. Nadie puede hacerse Admin desde la app: se autoriza con `python make_admin.py correo@ejemplo.com`.

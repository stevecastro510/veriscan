"""Uso: python make_admin.py correo@ejemplo.com  (el usuario debe estar registrado)"""
import sys
from sqlmodel import Session, select
from app.models import Usuario, engine

with Session(engine) as s:
    u = s.exec(select(Usuario).where(Usuario.correo_electronico == sys.argv[1].strip().lower())).first()
    if not u:
        sys.exit("No existe ese correo. Regístralo primero en la app.")
    u.tipo_usuario = "Admin"
    s.add(u); s.commit()
    print("Listo:", u.correo_electronico, "ahora es Admin")

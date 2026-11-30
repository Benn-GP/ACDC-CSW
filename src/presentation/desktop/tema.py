"""Paleta y tipografía de la app de escritorio (la misma identidad que la web)."""

import customtkinter as ctk

TINTA = "#13294B"
TINTA_2 = "#1D3A66"
TINTA_3 = "#2B4F86"
AMBAR = "#F2A900"
AMBAR_2 = "#FFC94A"
PAPEL = "#EEF2F6"
BLANCO = "#FFFFFF"
LINEA = "#D5DDE8"
TEXTO = "#1A2433"
TENUE = "#5B6B82"
OK = "#0E9F8E"
FALLA = "#D64545"


def fuentes():
    """Se crean después de la ventana principal (CTkFont necesita una raíz de Tk)."""
    familia = "Segoe UI"
    return {
        "titulo": ctk.CTkFont(family=familia, size=24, weight="bold"),
        "subtitulo": ctk.CTkFont(family=familia, size=17, weight="bold"),
        "normal": ctk.CTkFont(family=familia, size=14),
        "negrita": ctk.CTkFont(family=familia, size=14, weight="bold"),
        "chica": ctk.CTkFont(family=familia, size=12),
        "kpi": ctk.CTkFont(family=familia, size=30, weight="bold"),
        "marca": ctk.CTkFont(family=familia, size=22, weight="bold"),
    }


def boton(master, texto, comando, estilo="ambar", **kw):
    estilos = {
        "ambar": {"fg_color": AMBAR, "hover_color": AMBAR_2, "text_color": TINTA},
        "tinta": {"fg_color": TINTA, "hover_color": TINTA_2, "text_color": BLANCO},
        "sec": {"fg_color": BLANCO, "hover_color": PAPEL, "text_color": TINTA, "border_width": 2, "border_color": LINEA},
        "ok": {"fg_color": OK, "hover_color": "#0B8577", "text_color": BLANCO},
        "peligro": {"fg_color": BLANCO, "hover_color": "#FDEEEE", "text_color": FALLA, "border_width": 2, "border_color": FALLA},
    }
    opciones = {"height": 38, "corner_radius": 6, "font": ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), **estilos[estilo], **kw}
    return ctk.CTkButton(master, text=texto, command=comando, **opciones)

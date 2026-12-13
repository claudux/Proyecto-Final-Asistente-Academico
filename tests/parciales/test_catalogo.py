from api.logica import fuente, indicador


def test_catalogo_filtra_periodo_y_normaliza_nombre():
    assert indicador("Tasa de APROBACIÓN", 2025)["valores"] == {2025: 74}


def test_catalogo_abstiene_ante_un_periodo_ausente():
    assert indicador("aprobacion", 2026) is None


def test_contrato_del_catalogo_y_sus_fuentes():
    dato = indicador("retencion")
    assert set(dato) == {"nombre", "definicion", "valores", "unidad", "fuente"}
    assert all(isinstance(anio, int) and isinstance(valor, int) for anio, valor in dato["valores"].items())
    assert fuente(dato["fuente"])["fuente_id"] == dato["fuente"]
    assert fuente("FICHA-Z") is None

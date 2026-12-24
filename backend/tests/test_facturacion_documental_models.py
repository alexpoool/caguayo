from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel

# Importa los modelos para registrar todas las tablas en el metadata.
from src.models.facturacion_documental import (
    AuditoriaDocumental,
    FacturaVersion,
    ItemOfertaVersion,
)
from src.models.servicio import FacturaServicio, ItemFacturaServicio, ItemOferta


def test_modelos_documentales_registrados_en_metadata():
    tablas = SQLModel.metadata.tables
    assert "oferta_version" in tablas
    assert "items_oferta_version" in tablas
    assert "auditoria_documental" in tablas
    assert "factura_version" in tablas


def test_version_de_oferta_conserva_partidas_sin_fk_a_tareas():
    tabla = ItemOfertaVersion.__table__
    assert tabla.c.id_tarea_etapa_origen.nullable
    assert "tareas_etapa" not in {
        fk.column.table.name for fk in tabla.foreign_keys
    }


def test_factura_servicio_tiene_vinculos_documentales_y_unicidad():
    tabla = FacturaServicio.__table__
    assert "id_oferta" in tabla.c
    assert "id_oferta_version" in tabla.c
    assert "id_prefactura_origen" in tabla.c
    assert any(
        isinstance(constraint, UniqueConstraint)
        and constraint.name == "uq_factura_servicio_prefactura_origen"
        for constraint in tabla.constraints
    )
    indice = next(
        index for index in tabla.indexes
        if index.name == "uq_factura_servicio_oferta_emitida"
    )
    assert indice.unique
    assert "id_oferta" in [column.name for column in indice.columns]


def test_partida_oferta_conserva_referencia_historica_sin_fk_destructiva():
    tabla = ItemOferta.__table__
    assert tabla.c.id_tarea_etapa.nullable
    assert "id_tarea_etapa_origen" in tabla.c
    assert not any(
        fk.parent.name == "id_tarea_etapa_origen"
        for fk in tabla.foreign_keys
    )


def test_partida_factura_no_depende_de_la_tarea_para_conservarse():
    tabla = ItemFacturaServicio.__table__
    assert tabla.c.id_tarea_etapa.nullable
    assert "id_tarea_etapa_origen" in tabla.c
    assert not any(
        fk.parent.name == "id_tarea_etapa_origen"
        for fk in tabla.foreign_keys
    )


def test_auditoria_documental_contiene_responsable_y_snapshots():
    tabla = AuditoriaDocumental.__table__
    assert {"entidad_tipo", "entidad_id", "evento", "id_usuario",
            "motivo", "valores_anteriores", "valores_nuevos", "creado_en"} <= set(tabla.c.keys())



def test_factura_version_es_inmutable_y_unica_por_documento():
    tabla = FacturaVersion.__table__
    assert {"entidad_tipo", "entidad_id", "numero_version", "snapshot",
            "motivo", "id_usuario", "tipo_evento", "creado_en"} <= set(tabla.c.keys())
    restricciones = [
        constraint for constraint in tabla.constraints
        if isinstance(constraint, UniqueConstraint)
    ]
    assert any(
        tuple(column.name for column in constraint.columns)
        == ("entidad_tipo", "entidad_id", "numero_version")
        for constraint in restricciones
    )

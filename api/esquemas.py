"""Contratos públicos de la API académica."""

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description="Pregunta académica de 3 a 500 caracteres.",
        examples=["¿Cómo cambió la tasa de aprobación entre 2024 y 2025?"],
    )
    session_id: str = Field(
        default="demo",
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Identificador de sesión sin datos personales.",
        examples=["demo-01"],
    )


class RespuestaConsulta(BaseModel):
    estado: str = Field(description="respondida, sin_evidencia o bloqueada.")
    respuesta: str = Field(description="Respuesta académica o explicación de falta de datos.")
    fuentes: list[str] = Field(description="Fuentes ficticias observadas; vacía al abstenerse.")
    modo: str = Field(description="local o gemini; identifica cómo se obtuvo la respuesta.")
    trace_id: str | None = Field(default=None, description="Identificador de traza, si existe.")


class Salud(BaseModel):
    estado: str = Field(description="Estado del proceso HTTP.")
    modo: str = Field(description="Modo configurado para POST /consulta.")
    datos: str = Field(description="Naturaleza de las fuentes incluidas.")
    clave_gemini: str = Field(description="configurada o sin_clave; nunca muestra el valor.")


class IndicadorRespuesta(BaseModel):
    nombre: str = Field(description="Nombre del indicador ficticio.")
    definicion: str = Field(description="Definición usada en el catálogo.")
    valores: dict[int, int] = Field(description="Porcentajes por período disponible.")
    unidad: str = Field(description="Unidad de los valores.")
    fuente: str = Field(description="Identificador de la fuente ficticia.")


class FuenteRespuesta(BaseModel):
    fuente_id: str = Field(description="Identificador de la fuente ficticia.")
    descripcion: str = Field(description="Alcance de la fuente en el catálogo local.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que incumple una regla.")
    problema: str = Field(description="Descripción del problema sin repetir el valor recibido.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable para clientes de la API.")
    mensaje: str = Field(description="Explicación legible del error.")
    trace_id: str | None = Field(default=None, description="Traza cuando se rechazó la entrada de consulta.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Campos inválidos, solo cuando corresponde."
    )

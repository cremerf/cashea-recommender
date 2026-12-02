# ADR-002: Motor y entorno reproducible

**Estado:** Aceptado (2026-12-02)

## Contexto
La prueba exige dbt sobre DuckDB o Postgres local, un README con versiones fijadas y que funcione en una máquina limpia. Los evaluadores usan macOS.

## Decisión
**Base de datos.** Postgres 16.16 en Docker Compose (servicio `db`, sin puertos publicados al host).

**Aplicación.** El servicio `app` corre sobre `python:3.12.16-slim` con uv. Versiones fijadas:
- dbt-core 1.11.17;
- dbt-postgres 1.11.0.

**Dependencias.**
- El lock (`uv.lock`) se genera con `--no-config`.
- `[tool.uv] no-build = true`: solo se instalan wheels.

**Comandos.** Make es el punto de entrada: `make check` verifica los requisitos sin instalar nada.

## Opciones descartadas
- **DuckDB.** Tiene `ASOF JOIN` y no necesita servidor, pero se eligió Postgres por parecido a producción. Docker resuelve el costo del servidor.
- **dbt-core 1.12.x.** Depende de `dbt-core-experimental-parser`, que solo se distribuye como sdist (Rust, 4,7 KB). Habría que compilarlo en la máquina del evaluador.
- **Script de bash como entrada.** Make es la convención estándar.

## Consecuencias
- `implicit` requiere `libgomp1` en la imagen slim (es una librería de runtime, no implica compilar).
- El target `all` usa `$(MAKE)` recursivo, porque Make no corre dos veces el mismo target en una invocación.

## Validación
`make check && make all` desde cero. El lock resuelve con `--only-binary :all:` en `aarch64-apple-darwin`, `x86_64-manylinux_2_28` y `aarch64-manylinux_2_28`. Además, `tests/test_env.py`.

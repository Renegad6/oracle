# oracle
oracle-xe

## Oracle XE en el Codespace

1. Crea el archivo local de variables de entorno y cambia la contraseña de ejemplo:

   ```sh
   cp .env.example .env
   ```

2. Inicia Oracle XE:

   ```sh
   docker compose up -d
   ```

La base de datos queda disponible en `localhost:1521`, con el servicio `XEPDB1`.
El usuario `SYSTEM` usa la contraseña configurada en `.env`. Los datos se conservan
en `./oradata`, una carpeta del filesystem del Codespace montada en el contenedor;
la carpeta está excluida de Git.

Si ya usabas la configuración anterior, sus datos siguen en el volumen Docker
`oracle_data`, pero no se copian automáticamente a `./oradata`. No borres ese
volumen hasta haber migrado los datos que necesites.

Para comprobar el arranque y ver los registros:

```sh
docker compose ps
docker compose logs -f oracle-xe
```

Para detener el contenedor sin borrar los datos:

```sh
docker compose down
```

### Conectarse desde tu laptop

En tu laptop, instala y autentica GitHub CLI (`gh auth login`), y ejecuta el script
incluido en este repositorio. Usa el nombre del Codespace que aparece con `gh codespace list`:

```sh
./connect-oracle.sh <nombre-del-codespace>
```

Si el puerto local `1521` ya está ocupado, indica otro, por ejemplo:

```sh
./connect-oracle.sh <nombre-del-codespace> 11521
```

Mientras el script esté ejecutándose, configura tu cliente Oracle con host `localhost`,
el puerto local elegido y servicio `XEPDB1`. Mantén el puerto del Codespace en visibilidad
`Private`. La contraseña sigue estando en `.env` dentro del Codespace.

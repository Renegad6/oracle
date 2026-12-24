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
en el volumen Docker `oracle_data`.

Para comprobar el arranque y ver los registros:

```sh
docker compose ps
docker compose logs -f oracle-xe
```

Para detener el contenedor sin borrar los datos:

```sh
docker compose down
```

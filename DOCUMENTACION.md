# ExcelPDF

## 1. Descripcion general

ExcelPDF es una aplicacion web local que convierte archivos de Excel en documentos PDF. Permite cargar uno o varios libros de Excel, consultar sus hojas, decidir que contenido incluir y descargar el resultado desde el navegador.

La aplicacion esta construida con Flask y procesa los archivos en el servidor local. No necesita una base de datos ni un servicio externo para realizar las conversiones.

## 2. Funcionalidades

### Carga de archivos

- Permite seleccionar archivos desde el equipo.
- Permite arrastrar y soltar archivos en la zona de carga.
- Acepta archivos `.xlsx` y `.xlsm`.
- Permite cargar varios archivos en una misma conversion.
- Evita agregar dos veces el mismo archivo cuando coinciden su nombre y tamano.
- Rechaza archivos que no tengan una extension permitida.

### Seleccion de hojas

- Lee y muestra las hojas disponibles de cada libro.
- Incluye el modo **Todo el libro**, que incorpora todas las hojas.
- Incluye el modo **Elegir hojas**, que permite seleccionar hojas individualmente.
- Permite seleccionar todas las hojas con una sola accion.
- Muestra una lista independiente de hojas para cada archivo cargado.
- Exige que cada archivo tenga al menos una hoja seleccionada.

### Conversion a PDF

- Convierte las filas y columnas con contenido en tablas PDF.
- Ignora filas y columnas completamente vacias.
- Conserva los valores de las celdas como texto.
- Formatea fechas con el formato `DD/MM/YYYY HH:MM`.
- Escapa caracteres especiales para que se representen correctamente en el PDF.
- Ajusta el ancho de las columnas al contenido disponible.
- Repite la fila de encabezado cuando una tabla ocupa varias paginas.
- Crea una pagina independiente para cada hoja.
- Usa pagina A4 horizontal para facilitar la lectura de tablas anchas.

### Varios archivos

- Un solo archivo genera `excel-convertido.pdf`.
- Dos o mas archivos se convierten y se unen en un solo documento llamado `excel-consolidado.pdf`.
- Los archivos se procesan en el orden en que aparecen en la interfaz.

### Interfaz

- Interfaz en espanol.
- Logo y favicon propios de ExcelPDF.
- Estado visible durante la carga, conversion y descarga.
- Posibilidad de quitar archivos individualmente.
- Boton para limpiar toda la lista.
- Diseño adaptable para escritorio y movil.

## 3. Flujo de uso

1. Abrir la aplicacion en el navegador.
2. Arrastrar los archivos Excel a la zona de carga o seleccionarlos desde el equipo.
3. Esperar a que se carguen las hojas disponibles.
4. Elegir entre incluir todo el libro o seleccionar hojas concretas.
5. Pulsar **Convertir archivo** o **Convertir y unir**.
6. El navegador descarga automaticamente el PDF generado.

## 4. Estructura del proyecto

```text
ExcelPDF/
|-- app.py                         Aplicacion Flask y logica de conversion
|-- requirements.txt               Dependencias de Python
|-- DOCUMENTACION.md               Esta documentacion
|-- README.md                      Archivo de presentacion existente
|-- templetes/
|   |-- index.html                 Interfaz principal
|   `-- statis/
|       |-- app.js                 Logica de carga, seleccion y descarga
|       |-- style.css              Estilos de la interfaz
|       `-- favicon.svg             Icono de la pestaña del navegador
`-- venv/                          Entorno virtual local, si esta creado
```

Los nombres `templetes` y `statis` son intencionales en este proyecto. Flask esta configurado para utilizarlos como carpetas de plantillas y archivos estaticos.

## 5. Tecnologias y dependencias

- **Python**: lenguaje principal.
- **Flask**: servidor web y API.
- **openpyxl**: lectura de libros `.xlsx` y `.xlsm`.
- **ReportLab**: creacion de documentos PDF y tablas.
- **pypdf**: union de PDFs cuando se cargan varios archivos.
- **Gunicorn**: servidor WSGI disponible para entornos compatibles; no se utiliza al ejecutar localmente en Windows.

Las versiones minimas se encuentran en `requirements.txt`.

## 6. Rutas de la aplicacion

### `GET /`

Devuelve la interfaz principal de ExcelPDF.

### `POST /api/sheets`

Recibe un archivo en el campo `file` y devuelve sus hojas en formato JSON:

```json
{
  "sheets": ["Hoja1", "Hoja2"]
}
```

Se utiliza antes de la conversion para mostrar las opciones disponibles.

### `POST /api/convert`

Recibe:

- Uno o varios archivos en el campo `files`.
- La seleccion de hojas en el campo `sheet_selection`, como JSON.

Devuelve un archivo PDF descargable. Si ocurre un problema, responde con un mensaje JSON y el codigo HTTP correspondiente.

## 7. Validaciones y limites

- Tamano maximo total de una solicitud: 50 MB.
- Extensiones permitidas: `.xlsx` y `.xlsm`.
- No se aceptan solicitudes sin archivos.
- No se aceptan selecciones de hojas vacias.
- Si el libro no puede leerse, la aplicacion informa el error sin generar el PDF.

## 8. Ejecucion local

Con el entorno virtual creado y las dependencias instaladas, ejecutar desde la carpeta del proyecto:

```powershell
.\venv\Scripts\python.exe .\app.py
```

Despues abrir:

```text
http://127.0.0.1:5000
```

Si todavia no se han instalado las dependencias:

```powershell
.\venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Para detener el servidor, pulsar `Ctrl + C` en la terminal donde esta ejecutandose.

## 9. Seguridad y privacidad

Los archivos se envian al servidor Flask que esta ejecutandose. En una ejecucion local, el procesamiento ocurre en el propio equipo y no se configura almacenamiento permanente de los archivos.

Si la aplicacion se publica en Internet, conviene agregar autenticacion, limites de frecuencia, validacion mas estricta de archivos, HTTPS y una politica clara de eliminacion de datos.

## 10. Estado del despliegue

La configuracion especifica de Render fue retirada del proyecto. La forma verificada de uso actual es la ejecucion local con Flask mediante `app.py`.

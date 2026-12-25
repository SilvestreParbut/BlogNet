# Acerca de BlogNet

BlogNet es una aplicación para Linux y Windows que permite publicar y leer artículos y blogs entre usuarios sin necesidad de servidores centrales. Funciona sobre los principios del intercambio entre pares (P2P): cada usuario es, a la vez, lector y servidor del contenido que decide conservar.

BlogNet no tiene servidor, ni cuenta en la nube, no pertenece a ninguna empresa, no tiene interés por el blockchain de criptomonedas, no almacena ni vende tus datos y no te cobra por usarlo. Está basado en el concepto anarquista de "Apoyo Mutuo". Cuando publicas algo, son otros usuarios quienes lo mantienen vivo. Cuando guardas o respaldas, te conviertes en parte de la infraestructura que mantiene las ideas fluyendo.

---

## Cómo se mantiene vivo

Una sesión de BlogNet se llama **nodo**. Cuando un usuario publica un artículo, este llega a todos los nodos activos en ese momento. Como no hay servidores centrales, BlogNet usa el principio del **apoyo mutuo**: los artículos siguen disponibles mientras alguien (el autor o algún otro usuario que ha elegido libremente respaldarlo) conserve una copia y esté conectado.

Hay dos formas de respaldar los artículos de un autor:

- **Guardar** un artículo individual: se conserva en tu nodo y se ofrece a la red mientras estés conectado.
- **Seguir y Respaldar** a un autor: tu nodo descarga automáticamente todo lo que ese autor publique, mientras ambos estén en línea, y lo pone a disposición de la red. Es como convertir tu computador en un espejo del autor.

En ambos casos, le brindas presencia en la red al contenido cuando su autor original no está conectado. Si nadie guarda ni respalda, un artículo desaparece cuando el autor se desconecta.

El autor conserva el control: si borra un artículo, la red recibe una **lápida** firmada y los nodos que respaldaban el artículo, lo borran automáticamente, pues en BlogNet, se respeta el derecho al "olvido digital".

---

## Almacenamiento

De forma predeterminada, BlogNet asigna un tope de **100 MB** para almacenamiento local. Ese límite solo cuenta tus artículos propios y los guardados. Los artículos que ves en "Descubrir" pero no has guardado no ocupan ese espacio.

Como referencia:

- Hasta **~700 artículos** con una imagen cada uno.
- Hasta **~7.000 artículos** solo con texto (sin imágenes).

El límite puede cambiarse en cualquier momento desde la pestaña **Leyendo** → botón **Cambiar límite**. La barra de progreso muestra el uso actual. Cuando superas el 90 %, la aplicación te avisa.

---

## Formato de los artículos

Los artículos tienen formato enriquecido. Desde la pestaña **Redactar** puedes aplicar:

- **Tipografía**: Lora (serif, predeterminada) o Inter (sans).
- **Tamaño de letra**: 12 a 32 pt.
- **Alineación de párrafo**: izquierda, centro, derecha, justificado.
- **Énfasis**: negrita, cursiva, subrayado.
- **Títulos**: dos niveles, *Título* y *Subtítulo*.
- **Interlineado**: 1.0, 1.15, 1.5 o 2.0.
- **Imágenes**: se insertan en el texto con la alineación del párrafo (izquierda, centrada, derecha). No hay ajuste de texto alrededor de la imagen.
- **Limpiar formato**: devuelve el texto seleccionado al estilo predeterminado.

El editor incluye además botones de **deshacer** y **rehacer**, y un **contador de palabras y caracteres** en vivo (abajo a la izquierda).

---

## La interfaz, pestaña por pestaña

Desde cualquier pestaña puedes cambiar entre **modo claro y oscuro** (botón arriba a la derecha). A su lado, el selector de **idioma de la interfaz** traduce la aplicación a doce idiomas: español, inglés, alemán, francés, italiano, portugués, rumano, sueco, noruego, danés, ruso y árabe.

### Pestaña "Descubrir"

Al iniciar BlogNet por primera vez te encontrarás en esta pestaña. A la izquierda, se muestran **tarjetas** con cada artículo: título, autor, vista previa del texto, imagen si la tiene, y datos como si pertenece a una serie, su categoría, etiquetas, respaldos e idiomas disponibles.

BlogNet mantiene la lista actualizada en tiempo real a medida que los nodos anuncian contenido. También puedes forzar una actualización manual con el botón de refresco (🔄). Sobre las tarjetas puedes filtrar por **categoría**, **idioma** y **texto** (busca en título, etiquetas, autor, categoría y contenido). El botón **¡Sorpréndeme!** abre un artículo al azar de una categoría que aún no hayas leído.

Como no hay servidores centrales, es posible que la primera vez encuentres esta área vacía. No es un fallo. Conforme BlogNet crezca, y más usuarios decidan respaldar a los autores, más permanente será el contenido. Es el precio que pagamos por no depender de servidores ni empresas.

A la derecha de "Descubrir" verás un panel lateral con cajas informativas. Puedes configurarlo pulsando el botón de engranaje (⚙️) y elegir hasta tres de estas cinco:

- **Artículos más valorados**: se calculan combinando lecturas, respaldos y estrellas (★).
- **Temas populares**: etiquetas y categorías más frecuentes. Puedes filtrar por *Hoy*, *Esta semana* o *Este mes*.
- **Autores destacados**: por reputación global o en ascenso.
- **Colecciones destacadas**: las colecciones públicas más grandes de la red.
- **Conversaciones**: cadenas de artículos que responden a otros.

Las **colecciones** son agrupaciones de artículos de varios autores que un usuario decide reunir, a partir de los artículos que ha guardado o de los que él mismo ha publicado. Las **series** son artículos del mismo autor marcados como parte de una continuidad. Ambas pueden descargarse como EPUB y leerse de forma secuencial mediante hipervínculos en el propio artículo.

### Pestaña "Leyendo"

Al hacer doble clic sobre un artículo, se abre en esta pestaña, ocupando gran parte de la derecha de la pantalla. A la izquierda verás cuatro bloques:

- **Almacenamiento**: barra de uso, botón **Cambiar límite**.
- **Autores seguidos**: doble clic sobre un nombre abre su perfil en "Autores".
- **Artículos guardados**: doble clic abre el artículo. Botones **Borrar** y **Guardar EPUB**.
- **Recientes de seguidos**: últimos artículos de los autores que sigues.

En la parte inferior del artículo abierto aparecen los botones:

- **Guardar**: guarda ese artículo localmente y lo pone a disposición de la red mientras estés conectado.
- **Editar** y **Borrar**: aparecen cuando el artículo es tuyo.
- **Seguir autor**: añade al autor a tu lista de seguidos; sus artículos aparecerán en "Recientes de seguidos".
- **Seguir y Respaldar**: además de lo anterior, descarga automáticamente todo lo que el autor publique (lo ya publicado y lo futuro) mientras ambos estén en línea, y lo pone a disposición de la red.
- **Ver autor**: abre la pestaña "Autores" en el perfil de ese autor.
- **↩️ Responder**: abre la pestaña "Redactar" para escribir un artículo en respuesta al autor. Como veremos, en BlogNet las respuestas son artículos, no comentarios.
- **Quitarme la etiqueta**: aparece si tu nombre está entre las etiquetas del artículo. Sirve para que la red retire tu nombre del mismo.
- **★**: las estrellas equivalen a un "me gusta". No puedes dar estrella a un artículo propio y solo puedes dar una estrella por artículo.
- **A+ y A-**: aumentan o reducen el tamaño del texto del artículo para ajustarlo a tu comodidad visual.
- **Traducciones**: solo aparece si el autor ha añadido traducciones. El menú permite cambiar entre el original y cada versión disponible.

Si el artículo pertenece a una serie, verás un recuadro arriba con *Parte X de Y: nombre de la serie*. Pulsando ese nombre vas al perfil del autor con la serie seleccionada. Los enlaces *Volver a la parte anterior* y *Leer siguiente parte* permiten recorrer la serie en secuencia.

Al pie del artículo está la firma del autor (*Por: …*) y, si procede, la referencia al artículo original al que responde. Ambos son pulsables.

**Guardar EPUB** exporta *todos* tus artículos guardados como un único libro en formato epub.

### Pestaña "Redactar"

El editor ocupa la mayor parte de la derecha, con la barra de herramientas encima. A la izquierda se ubican los metadatos del artículo:

- **Título**
- **Etiquetas** (separadas por comas; aquí también puedes etiquetar a otros usuarios escribiendo su nombre exacto)
- **Categoría**
- **Idioma del artículo**: el idioma original del texto. La opción *Automático* usa el idioma de la interfaz.
- **Serie (opcional)**: si escribes una historia o publicas algo por partes, escribe un nombre de serie. El campo **Número en la serie** permite fijar el número a mano (0 = automático: se numera por orden de publicación). Los nombres de serie ya usados aparecen en el desplegable.
- **Idioma de edición**: solo cambia si has añadido traducciones. Permite editar cada versión por separado.
- **🌐 Añadir traducción**: abre un diálogo para elegir un idioma. Al confirmarlo, se cambia el editor a ese idioma. Ahí escribes el título, las etiquetas y el contenido de la traducción, que queda ligada al artículo original.

Las traducciones funcionan como un artículo paralelo. Si un usuario con la interfaz en alemán ve un artículo español que tiene traducción al alemán, verá la tarjeta con el título y la vista previa en alemán, y lo abrirá en alemán por defecto.

- **Cargar Borrador** y **Guardar Borrador**: se explican solos.
- **Publicar artículo** / **Publicar respuesta**: si estás creando un original dice "Publicar artículo"; si estás respondiendo a otro, "Publicar respuesta". Al editar un artículo o respuesta ya existente, dice "Guardar cambios".

**Anti-spam de publicación**: para evitar el spam, solo puedes publicar un artículo nuevo cada **5 minutos**. Las ediciones no cuentan. Si intentas publicar antes de tiempo, BlogNet te ofrece guardarlo como borrador. Las respuestas tienen además un mínimo de 100 palabras y un filtro anti-repetición (letras o palabras repetidas en exceso se rechazan).

### Pestaña "Mi espacio"

A la izquierda:

- **Mi perfil**: nombre de usuario, descripción y horario de conexión habitual. El horario se anuncia a la red y se muestra en la hora local de quien visita tu perfil.
- **Exportar Identidad** / **Importar Identidad**: ver más abajo.
- **Mis artículos publicados**: tabla con título, serie y acciones (editar / borrar). Doble clic abre el artículo.
- **Autores seguidos**: doble clic abre el perfil del autor.

A la derecha:

- **Colecciones** que has creado, con botones **Crear Colección**, **Borrar Colección**, **Editar Colección** y **Descargar EPUB**.
- **Series** que has creado, con su botón de descarga como EPUB.

### Pestaña "Autores"

Si no has seleccionado ningún autor, verás un aviso. Al elegir uno (desde el panel derecho de la misma pestaña, o pulsando *Ver autor* en cualquier artículo) se muestra:

- Nombre, descripción, horario de conexión y estado (en línea / desconectado / tú).
- **Artículos publicados** del autor (título y serie).
- **Autores seguidos** (para ti, no para el autor mostrado).
- Botones **Seguir**, **Seguir y Respaldar**, **Dejar de seguir**, **Dejar de respaldar**. En tu propio perfil estos botones se ocultan.
- A la derecha, **Colecciones** creadas por ese autor y **Series** que ha marcado como continuidad. Ambas descargables como EPUB.

### Pestaña "Avisos"

Aquí llegan las notificaciones:

- **Te etiquetaron en**: alguien escribió tu nombre en las etiquetas de un artículo.
- **A {autor} le gustó tu artículo**: alguien ha dado estrella a uno de tus artículos.
- **{autor} te ha empezado a seguir** o **a respaldar**.
- **{autor} está respaldando tu artículo**.
- **{autor} te mencionó en**: alguien escribió `@tunombre` en el texto de su artículo.
- **Te incluyeron en la colección**: alguien añadió un artículo tuyo a una de sus colecciones.

Botones: **Quitarme la etiqueta** (para el aviso seleccionado si es de etiqueta), **Borrar aviso** y **Limpiar bandeja**. La pestaña muestra "Avisos (¡Nuevo!)" hasta que entras a ella por primera vez.

---

## Identidad y respaldo de tu cuenta

En BlogNet **no existen cuentas de usuario ni servidores que las gestionen**. Tu identidad es:

- Una **llave criptográfica** que se guarda en `blog_state/identidad.key`. Con ella se firman todos tus artículos, lo que permite a otros nodos verificar que son tuyos.
- Una **base de datos local** con tus artículos, guardados, avisos y preferencias.

**Exportar Identidad** crea un archivo `.blognet` con ambas cosas empaquetadas. **Importar Identidad** lo restaura y reinicia la aplicación. Úsalo antes de formatear tu equipo, cambiar de computador o como copia de seguridad periódica.

Importante: importar una identidad **sustituye todo** (identidad, artículos propios, guardados, avisos). Es una operación destructiva. Si pierdes el archivo de identidad y borras `blog_state/`, no hay forma de recuperar tu cuenta: nadie más tiene esa llave.

---

## Limitaciones y decisiones de diseño

- **No hay comentarios ni mensajes directos**: toda interacción es a través de artículos. Para responder a un artículo se publica otro artículo con el botón *Responder*, que etiqueta automáticamente al autor original; así se forman las "conversaciones".
- **Guardar no es inmortal**: si el autor borra un artículo, este se elimina también de los guardados de otros nodos. Es una decisión de diseño para preservar el control del autor sobre lo que firmó.
- **Filtro por idioma**: filtra por el idioma original del artículo, no por sus traducciones. Un artículo español con traducción al inglés aparecerá al filtrar por español.
- **Tamaño máximo de artículo**: 5 MB. Si alguien intenta publicar algo mayor, la red lo rechaza. Las imágenes se insertan como JPEG a calidad 75 y lado máximo 800 px, así que en la práctica no es un problema.
- **Anti-spam**: 5 minutos entre publicaciones nuevas; mínimo 100 palabras y filtro de repetición en respuestas.
- **Contar una lectura**: solo cuenta tras permanecer en el artículo aproximadamente la mitad del tiempo estimado de lectura (con un mínimo de 5 segundos).
- **Red local**: los nodos anuncian su IP local en la red. En una LAN funciona directamente; entre redes distintas la conexión directa puede fallar sin configuración adicional.
- **Horario del perfil**: se muestra, no se impone. BlogNet no impide que te conectes fuera de tu horario anunciado.
- **Etiquetas y menciones**: la coincidencia con el nombre de usuario es exacta (insensible a mayúsculas). Los nombres con espacios no coinciden con `@menciones`.
- **Avisos y bloqueos**: de momento no hay forma de silenciar a un usuario concreto; puedes borrar avisos individuales o limpiar la bandeja entera.

---

## Cómo empezar en cinco pasos

1. Instala BlogNet y ábrelo. En la pestaña **Mi espacio**, escribe tu nombre de usuario y pulsa **Guardar Perfil**.
2. En **Redactar**, escribe un artículo: título, etiquetas, categoría y contenido. Pulsa **Publicar artículo**.
3. Invita a alguien a la misma red local para que BlogNet empiece a tener contenido que mostrar. Cuando esa persona publique, verás sus tarjetas en **Descubrir**.
4. Guarda un artículo ajeno que te interese (botón **Guardar**) o pulsa **Seguir y Respaldar** sobre un autor. Estás contribuyendo a que el contenido de la red siga en pie.

---

## Preguntas frecuentes

**¿Por qué no veo artículos en "Descubrir"?**  
Porque no hay otros nodos conectados en tu red en este momento, o nadie ha publicado aún. BlogNet no tiene un catálogo central: Descubrir es lo que la red te está ofreciendo ahora mismo.

**¿Qué pasa si borro un artículo mío?**  
Se envía una lápida firmada a la red. Los nodos que lo tuvieran guardado lo eliminan. Es irreversible.

**¿Puedo escribir en otro idioma?**  
Sí. Cada artículo tiene un idioma original, y puedes añadir traducciones. Las traducciones son artículos paralelos con su propio título y contenido.

**¿BlogNet funciona sin conexión?**  
Puedes ver tus artículos propios, tus guardados, tus avisos y editar. No puedes publicar ni descargar artículos nuevos de otros nodos.

**¿Dónde están mis datos?**  
En `blog_state/`, junto al ejecutable o al script. Ahí viven `app_data.db`, `identidad.key` y el log de errores `blognet_errors.log` (útil para diagnosticar problemas).

**¿Y si quiero borrar mi cuenta?**  
BlogNet no tiene cuentas. Si borras `blog_state/`, desaparecen tu identidad, tus artículos y tus guardados locales. Los artículos que otros nodos habían guardado seguirán allí hasta que borren sus copias o el autor los borre (pero al perder tu llave, no podrás firmar borrados de esos artículos). Es la contrapartida de no tener servidor.


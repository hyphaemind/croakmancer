# Revisión de licencias de proveedores de IA y terceros, Croakmancer

Este documento es un resumen de investigación sobre condiciones publicas de terceros, no es asesoria legal. Fue preparado para uso interno del equipo y no sustituye la opinion de un abogado con licencia, especialmente en materia de juego de dinero real, propiedad intelectual y proteccion de datos. Fecha de verificacion de todas las fuentes: 2026-11-25.

Metodologia: se consultaron paginas oficiales de cada proveedor mediante busqueda y extraccion web el 2026-11-25. Cuando una pagina no pudo recuperarse integramente, se indica explicitamente en vez de suponer su contenido. Todas las citas textuales se dejan en el idioma original (ingles) entre comillas, seguidas de su interpretacion en espanol, para no alterar el significado juridico del texto original.

## 1. Resumen ejecutivo (semaforo por proveedor)

| Proveedor | Riesgo | Razon principal |
|---|---|---|
| Meshy (imagenes nano-banana-pro) | Amarillo | Uso comercial y distribucion en el juego parecen permitidos en plan de pago, pero el ToS advierte que el output puede no ser unico y no garantiza no infraccion; falta confirmar el paso de terminos de Google/Gemini para nano-banana-pro. |
| ElevenLabs (Sound Effects) | Rojo | La Prohibited Use Policy vigente prohibe literalmente "operar o facilitar apuestas con dinero real"; ademas el Exhibit 4 prohibe distribuir el output como archivo aislado o como parte de una libreria de sonidos, lo que es ambiguo para un sprite de audio descargable por el navegador. |
| Real-ESRGAN ncnn Vulkan | Verde | Licencia MIT permisiva verificada en GitHub, sin restriccion de uso comercial, de dominio o de redistribucion, solo exige conservar el aviso de copyright. Nota: el expediente interno la describe como BSD-3-Clause; esto no coincide con lo verificado (ver seccion 3). |
| Stake Engine (contrato de distribucion) | Amarillo | El FAQ publico confirma que se permite arte o musica generada por IA, pero traslada toda la responsabilidad de los derechos comerciales al desarrollador; el contrato de licencia exige que el desarrollador pueda sublicenciar a MRNV/Stake todo lo incorporado al juego. |

## 2. ElevenLabs (Sound Effects, plan de pago asumido Starter o superior)

Fuentes principales: Terminos de Servicio (`https://elevenlabs.io/terms-of-use`, actualizados el 09 de octubre de 2026), Politica de Uso Prohibido (`https://elevenlabs.io/use-policy`, actualizada el 09 de octubre de 2026), Terminos ElevenCreative con el Exhibit 4 de Sound Effects (`https://elevenlabs.io/creative-terms`, actualizados el 09 de octubre de 2026), Centro de ayuda sobre publicacion de contenido (`https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform`), Centro de ayuda sobre fin de suscripcion (`https://elevenlabs.io/docs/help-center/account/general/what-happens-to-my-content-after-my-subscription-ends`), pagina de precios (`https://elevenlabs.io/pricing`).

### Quien es dueno del output
Los Terminos de Servicio estandar (no Enterprise) no contienen una clausula explicita de "usted es dueno del Output"; lo que otorgan es una licencia de uso, incluyendo licencia comercial en planes de pago. Cita: "if you access or use our Services free of charge (such a user, a Free User), you may only use the Services for non-commercial purposes; if you access or use our Services through a paid subscription plan (such a user, a Paid User), you may use the Services for commercial purposes" (`https://elevenlabs.io/terms-of-use`). La propiedad plena explicita del Output solo aparece en el EULA de Enterprise ("Customer is and shall remain the sole and exclusive owner... of Output", `https://elevenlabs.io/enterprise-eula`), que no aplica a un plan de autoservicio como Starter.

### Uso comercial permitido y en que planes
Si, pero solo en planes de pago. Cita del centro de ayuda: "The free plan does not include a commercial license and cannot be used for any commercial purpose... All paid plans include a commercial license, provided you're not using Beta Services" (`https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform`). La pagina de precios confirma que el plan Starter (USD 6 al mes) ya incluye "Commercial License" (`https://elevenlabs.io/pricing`).

### Requisito de atribucion
Solo para el plan gratuito o uso sin sesion iniciada. Cita: "If you publish content generated using our Services on a free plan or without being signed-in to your account, you must attribute it to ElevenLabs by including 'elevenlabs.io' or '11.ai' in the title" (`https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform`). En plan de pago no se exige atribucion.

### Restriccion sobre apuestas o juego de dinero real
Hallazgo critico: la Politica de Uso Prohibido vigente prohibe expresamente "Operating or facilitating real-money gambling or exploiting or targeting individuals in a real-money gambling or predatory lending context" (`https://elevenlabs.io/use-policy`, seccion "Dangerous, Harmful and Restricted Activities"). El texto no distingue entre operar una plataforma de apuestas y producir efectos de sonido que terminan integrados en un juego de casino distribuido por terceros, por lo que la aplicacion de esta clausula a Croakmancer es ambigua y debe aclararse directamente con ElevenLabs antes de lanzar con dinero real (ver borrador de correo en la seccion 6).

### Restriccion de redistribuir los archivos generados dentro de un producto descargable
Esta es la segunda restriccion critica. El Exhibit 4 (Sound Effects) de los terminos ElevenCreative dice: "You may exercise those rights only in respect of Output combined with other material, and you may not sell, resell, license, sublicense, distribute, or otherwise commercially exploit Output, or any part of it, on a standalone basis, or make Output available as isolated audio files or samples, or as part of any sound, sample, effects, or music library or other collection of sounds" (`https://elevenlabs.io/creative-terms`). Un juego web que envia al navegador del jugador archivos .ogg/.m4a/.wav individuales o un audio sprite (coleccion de sonidos concatenados con mapa de tiempos) puede interpretarse como "isolated audio files" o como "collection of sounds", lo cual el texto prohibe fuera de Community Sharing. La nota interna existente en el repositorio de skills (`ai-audio-licensing.md`) ya senalaba este riesgo y se confirma vigente con el texto actual del 09 de octubre de 2026.

### Obligacion si termina la suscripcion
Los derechos sobre contenido generado durante un periodo pagado persisten indefinidamente. Cita: "Once your subscription ends, you will still have a commercial license to use whatever you generated during that subscription forever. However, audio generated outside of a subscription will always require attribution" (`https://elevenlabs.io/docs/help-center/account/general/what-happens-to-my-content-after-my-subscription-ends`). Esto significa que mantener la suscripcion activa durante la generacion es lo relevante, no mantenerla activa de forma perpetua despues del lanzamiento, aunque la disponibilidad de los archivos en la cuenta de ElevenLabs no esta garantizada indefinidamente.

### Requisito de divulgacion de IA
Los Terminos de Servicio y la Politica de Uso Prohibido no imponen al cliente un deber general de divulgar que el audio fue generado por IA fuera del requisito de atribucion del plan gratuito ya descrito. No se encontro una clausula contractual de ElevenLabs que obligue a etiquetar el SFX como "generado por IA" en un producto comercial de pago. Aparte de ello, existen posibles obligaciones de divulgacion bajo leyes externas a ElevenLabs, por ejemplo el articulo 50 del Reglamento de IA de la Union Europea sobre contenido sintetico, que son responsabilidad del estudio y no de ElevenLabs; esto se menciona unicamente como referencia externa (`https://klarvo.io/ai-tools/elevenlabs/`) y no se verifico como documento oficial de un organismo regulador en esta revision.

### Indemnizacion y limites de garantia relevantes para reclamos de propiedad intelectual
En los Terminos de Servicio estandar la indemnizacion corre en una sola direccion, del cliente hacia ElevenLabs, no al reves: "you will indemnify, defend (at our option), and hold harmless ElevenLabs... from and against any losses... arising out of or related to: (a) your access to or use of the Services; (b) the Content or Feedback; (c) your violation of these Terms; (d) your violation, misappropriation, or infringement of any rights of another" (`https://elevenlabs.io/terms-of-use`, seccion 9). No existe una indemnizacion de ElevenLabs hacia el cliente por reclamos de infraccion de propiedad intelectual de terceros en el plan estandar; esa proteccion solo aparece en el EULA de Enterprise (seccion 8.2, `https://elevenlabs.io/enterprise-eula`). Ademas, el Output se entrega "as is", sin garantia de no infraccion: "ElevenLabs disclaims all warranties with respect to the foregoing, including implied warranties of merchantability, fitness for a particular purpose, title, and non-infringement" (`https://elevenlabs.io/terms-of-use`, seccion 10). La responsabilidad total de ElevenLabs esta limitada al mayor entre 100 USD o lo pagado en los ultimos 12 meses (`https://elevenlabs.io/terms-of-use`, seccion 11).

## 3. Meshy (imagenes con el modelo nano-banana-pro)

Fuentes principales: Terminos de Servicio (`https://www.meshy.ai/terms-of-use`, actualizados el 19 de septiembre de 2026), FAQ de precios (`https://www.meshy.ai/pricing`), centro de ayuda sobre propiedad de los modelos (`https://help.meshy.ai/en/articles/10137554-what-is-the-ownership-of-the-generated-models`), centro de ayuda sobre uso comercial (`https://help.meshy.ai/en/articles/9992001-can-i-use-meshy-assets-commercially-license-copyright-explained`, `https://help.meshy.ai/en/articles/16102098-can-i-use-meshy-assets-commercially`), documentacion de la API de Text to Image (`https://docs.meshy.ai/en/api/text-to-image`).

### Confirmacion del nivel de plan usado
La documentacion de la API confirma que el modelo nano-banana-pro requiere plan de pago: "nano-banana-pro: the Pro model, with higher quality. Needs a Pro plan or higher. On a lower plan, it returns 402" (`https://docs.meshy.ai/en/api/text-to-image`). Dado que el proyecto uso especificamente nano-banana-pro, esto confirma documentalmente que la cuenta operaba en plan Pro o superior, no en el plan gratuito; no es una suposicion sino un hecho verificable por la propia restriccion tecnica de la API.

### Quien es dueno del output
En plan de pago, el cliente es dueno. Cita: "Customers on a paid Meshy plan have the option to keep their User Content private... As between Meshy and those Customers on a paid Meshy plan, and to the extent possible under applicable law, such customers on a paid Meshy plan own their Customer Output" (`https://www.meshy.ai/terms-of-use`, seccion 3.2). En plan gratuito, Meshy conserva la propiedad y solo otorga una licencia CC BY 4.0: "Customers using Meshy's Services under the free plan... acknowledge and agree that Meshy owns all right, title, and interest... and makes such rights available to free plan customers under the Creative Commons Attribution 4.0 International License" (misma fuente).

### Uso comercial permitido y en que planes
Permitido en ambos planes, a diferencia de ElevenLabs. Cita: "Yes. Under our Terms of Use, if you are a paid customer, you own the assets created through our platform... If you are on a free plan, we grant you a CC BY 4.0 license instead" (`https://help.meshy.ai/en/articles/9992001-can-i-use-meshy-assets-commercially-license-copyright-explained`).

### Requisito de atribucion
Solo en plan gratuito, con formato sugerido "Model created with Meshy, CC BY 4.0 License" en la descripcion del proyecto (`https://help.meshy.ai/en/articles/10137554-what-is-the-ownership-of-the-generated-models`). En plan de pago no se requiere atribucion.

### Restriccion sobre apuestas o juego de dinero real
No se encontro ninguna clausula que mencione explicitamente apuestas, casino o juego de dinero real en los Terminos de Servicio, en la pagina de precios ni en los articulos del centro de ayuda consultados. Esto se reporta como ausencia de hallazgo en las paginas revisadas, no como garantia de que no exista alguna restriccion en otro documento de Meshy no indexado o no encontrado en esta busqueda.

### Restriccion de redistribuir los archivos generados dentro de un producto descargable
No se encontro una restriccion equivalente a la de ElevenLabs. El articulo del centro de ayuda indica expresamente que los modelos generados en plan de pago pueden usarse "in client-facing games, apps, marketing, or products" (`https://help.meshy.ai/en/articles/16102098-can-i-use-meshy-assets-commercially`). Sin embargo, el output puede incluir metadatos o marcas de agua legibles por maquina que el usuario no puede remover: "The Service may include machine-readable metadata, digital watermarks, or other identifiers in Customer Output to identify that the Customer Output was generated by AI. You agree not to remove, alter, disable, or otherwise tamper with such identifiers" (`https://www.meshy.ai/terms-of-use`, seccion 2.4). Esto es relevante porque el flujo de trabajo del proyecto reescala las imagenes con Real-ESRGAN, un proceso que puede alterar o destruir metadatos o marcas de agua invisibles sin que el equipo lo note.

### Obligacion si termina la suscripcion o se baja de plan
Los derechos quedan ligados al plan vigente al momento de la generacion, no al plan actual. Cita: "Ownership rights are generally tied to the plan you were on at the time of generation. If you created a model while on a paid plan and later downgrade to the free plan, models you already generated under the paid plan keep the rights associated with that paid generation" (`https://help.meshy.ai/en/articles/16102098-can-i-use-meshy-assets-commercially`).

### Requisito de divulgacion de IA
No existe una obligacion contractual explicita de divulgar al jugador final que el arte fue generado por IA; la unica obligacion encontrada es no remover los marcadores tecnicos que Meshy pueda insertar (seccion 2.4 citada arriba), y la obligacion de atribucion del plan gratuito.

### Indemnizacion y limites de garantia relevantes para reclamos de propiedad intelectual
El output se entrega sin garantia de no infraccion ni de unicidad: "MESHY HEREBY DISCLAIMS... ALL WARRANTIES OF ANY KIND... INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY, NON-INFRINGEMENT, AND FITNESS FOR A PARTICULAR PURPOSE. FURTHER... THE SERVICE MAY GENERATE SIMILAR OR IDENTICAL 3D MODELS FOR DIFFERENT USERS... MESHY DOES NOT GUARANTEE THE UNIQUENESS OF THE CUSTOMER OUTPUT" (`https://www.meshy.ai/terms-of-use`, seccion 7.2). La indemnizacion tambien corre del cliente hacia Meshy, no al reves: "You agree to... defend, indemnify, and hold harmless Meshy... from and against any and all third party claims... arising from or related to: (i) your unauthorized use of the Service; (ii) your breach of any provision in this Agreement; or (iii) your violation of applicable laws" (misma fuente, seccion 8). La responsabilidad de Meshy esta limitada al monto pagado por el cliente en los ultimos 12 meses (misma fuente, seccion 9).

### Terminos del modelo subyacente (Google Gemini, nano-banana-pro)
Nano-banana-pro es un modelo de imagenes de Google Gemini servido a traves de la API de Meshy, por lo que el cliente de Meshy no contrata directamente con Google para este modelo; el contrato operativo es el de Meshy, que indica que los productos de terceros incorporados al servicio "are subject to their own terms and conditions which may be presented to you for acceptance by website link or otherwise... You shall comply with all such applicable terms" (`https://www.meshy.ai/terms-of-use`, seccion 2.7), sin que se haya encontrado en esta revision un enlace especifico de Meshy que traslade al cliente los terminos de Google para nano-banana-pro. De referencia, los Terminos Adicionales de la API de Gemini de Google indican que Google no reclama propiedad sobre el contenido generado y que el contenido puede no ser unico: "Google won't claim ownership over that content. You acknowledge that Google may generate the same or similar content for others and that we reserve all rights to do so" (`https://aistudio.google.com/docs/terms`), pero no fue posible confirmar si esta clausula aplica directamente al flujo de nano-banana-pro consumido via Meshy o si Meshy actua como unico responsable contractual frente al cliente final. Esto debe aclararse con soporte de Meshy (ver seccion 6).

## 4. Real-ESRGAN ncnn Vulkan

Fuente: archivo LICENSE del repositorio oficial en GitHub, obtenido integramente el 2026-11-25 (`https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/blob/master/LICENSE`, texto identico en `https://raw.githubusercontent.com/xinntao/Real-ESRGAN-ncnn-vulkan/master/LICENSE`).

Correccion respecto a la nota interna: el texto verificado es la licencia MIT, no BSD-3-Clause como se indicaba en el contexto de este encargo. Cita completa del encabezado: "The MIT License (MIT), Copyright (c) 2021 Xintao Wang" y, para el componente incluido realsr-ncnn-vulkan, "The MIT License (MIT), Copyright (c) 2019 nihui". Ambas son licencias permisivas casi identicas en efectos practicos a BSD-3-Clause: permiten uso, copia, modificacion, fusion, publicacion, distribucion, sublicencia y venta sin regalias, sin restriccion de uso comercial ni de juego de dinero real, con la unica condicion de conservar el aviso de copyright y el texto de la licencia en las copias del software, y sin ninguna garantia ("THE SOFTWARE IS PROVIDED AS IS, WITHOUT WARRANTY OF ANY KIND"). No hay obligacion de atribucion visible al usuario final del juego, solo de mantener el aviso en las copias del propio software o su documentacion; dado que Real-ESRGAN se usa como herramienta de produccion y no se redistribuye su codigo fuente dentro del juego, el riesgo practico es minimo, aunque se recomienda incluir una nota de agradecimiento en un archivo de creditos de terceros como buena practica, no como obligacion legal estricta.

## 5. Stake Engine

Fuentes: Terminos y condiciones del contrato de licencia de juego (`https://stake-engine.com/docs/terms`), preguntas frecuentes (`https://stake-engine.com/docs/faq`), guia de aprobacion (`https://stake-engine.com/docs/approval-guidelines`). No se encontro en los fragmentos consultados una fecha de "ultima actualizacion" visible para el documento de terminos; se reporta esta ausencia en vez de asumir una fecha.

El FAQ confirma expresamente que el uso de arte o musica generada por IA esta permitido, pero traslada toda la responsabilidad de los derechos comerciales al desarrollador: "Can I use AI-generated art or music? Yes, but it needs the same polish as any other asset to rate well. You're responsible for holding the commercial rights to every asset in your game" (`https://stake-engine.com/docs/faq`). La guia de aprobacion anade que "Team names, game titles, and assets must comply with intellectual property/copyright law. Infringement is grounds for rejection" (`https://stake-engine.com/docs/approval-guidelines`).

El contrato de licencia (terminos y condiciones) establece que el desarrollador otorga a MRNV (la entidad vinculada a Stake) una licencia exclusiva, irrevocable y perpetua sobre todos los derechos de propiedad intelectual del juego, incluyendo graficos y software: "the Developer hereby grants to MRNV and / or Nominee an exclusive... irrevocable, perpetual... licence under the Game Rights to do the following acts... install, integrate, host and use the Game on the Website... MRNV may sub-license its rights in the Game, Developer Materials and Game Documentation to its Affiliates and to Stake and/or any third party hosting provider" (`https://stake-engine.com/docs/terms`, clausulas 4.4 y 4.9). El desarrollador tambien garantiza que el uso del juego no infringe derechos de terceros y debe revelar previamente cualquier contrato o licencia de terceros relacionado con el juego: "the Developer warrants that the use and/or exploitation of the Game... does not infringe the Intellectual Property Rights of any third-party" y "The Developer shall disclose all third-party contracts or licences related to the Game prior to the Commencement Date. If any such contracts exist, the Developer shall obtain consents to sublicense them to MRNV... or ensure that MRNV's continued use will not be affected" (misma fuente). Esto implica que, si las restricciones de redistribucion de ElevenLabs (seccion 2) resultan aplicables a este proyecto, el estudio podria no estar en condiciones de otorgar a MRNV y a Stake el derecho de sublicenciar esos activos de audio tal como exige el contrato, lo que convierte la consulta directa a ElevenLabs en una condicion previa razonable antes de activar el juego con dinero real.

## 6. Acciones concretas recomendadas

1. Mantener activo el plan de pago de ElevenLabs y el plan Pro o superior de Meshy durante todo el periodo en que se generaron los activos, y conservar comprobantes de facturacion y de nivel de plan de esas fechas, ya que los derechos quedan ligados al momento de generacion, no al estado actual de la cuenta.
2. Mantener y versionar el archivo de procedencia (jobs.json o equivalente) con fecha, modelo, proveedor, plan vigente y prompt de cada activo generado, como evidencia de cumplimiento ante una auditoria o reclamo.
3. No tratar el empaquetado de los SFX de ElevenLabs en un audio sprite o en archivos .ogg/.m4a/.wav descargables como solucion legal al Exhibit 4; aunque dificulta tecnicamente la extraccion aislada por un jugador curioso, el texto de la clausula prohibe literalmente "make Output available as isolated audio files or samples", y un archivo descargado por el navegador sigue siendo, tecnicamente, un archivo aislado accesible. Obtener una aclaracion escrita de ElevenLabs antes de lanzar con dinero real es la accion de mayor prioridad de este informe.
4. Enviar a ElevenLabs la pregunta especifica sobre la clausula de apuestas con dinero real de la Politica de Uso Prohibido antes de activar el juego en modo real-money, dado que el texto actual prohibe literalmente "facilitar" ese tipo de actividad.
5. Preguntar a Meshy si los terminos de Google para nano-banana-pro (Gemini) se trasladan al cliente final de la API y si existe alguna restriccion adicional de uso en productos de apuestas.
6. Verificar si el flujo de reescalado con Real-ESRGAN elimina marcas de agua o metadatos que Meshy inserta en el output (clausula 2.4 de sus terminos) y documentar el resultado de esa verificacion.
7. Incluir en la documentacion interna del estudio (no necesariamente visible al jugador) un archivo de creditos de terceros que mencione Real-ESRGAN (MIT) y, si se decide operar alguna vez en plan gratuito de Meshy, la atribucion CC BY 4.0 correspondiente; en plan de pago de Meshy esto no es obligatorio pero no genera riesgo adicional.
8. Antes de la aprobacion de Stake Engine, revisar con un abogado si el estudio puede, en los hechos, otorgar a MRNV y Stake el derecho de sublicenciar los activos de ElevenLabs incorporados al juego, a la luz de la clausula 4.9 del contrato de Stake Engine y del Exhibit 4 de ElevenLabs.
9. Conservar copia local (PDF o captura fechada) de cada pagina de terminos citada en este informe, ya que las paginas de ElevenLabs y Meshy se actualizaron en octubre y septiembre de 2026 respectivamente y pueden volver a cambiar sin aviso previo mayor a 7 dias en el caso de Meshy.

## 7. Borradores de correo a soporte

### Correo a ElevenLabs (support@elevenlabs.io)

Asunto: Aclaracion sobre Exhibit 4 (Sound Effects) y Prohibited Use Policy para un juego de casino web

Cuerpo:
Hola equipo de ElevenLabs,

Somos un estudio que desarrolla un juego de slot (tragamonedas) en formato web/HTML5 para la plataforma Stake Engine, actualmente en revision, sin aprobacion aun para operar con dinero real. Usamos Sound Effects en un plan de pago para generar aproximadamente 60 tomas de efectos de sonido, que procesamos y empaquetamos como archivos .ogg/.m4a/.wav dentro de un audio sprite que se descarga en el navegador del jugador junto con el resto de los recursos del juego, combinados con musica y animaciones propias generadas por codigo.

Tenemos dos dudas puntuales sobre el Exhibit 4 de los ElevenCreative Terms y la Prohibited Use Policy vigentes, fechadas el 09 de octubre de 2026:

1. El Exhibit 4 indica que el Output no puede distribuirse "on a standalone basis" ni "as isolated audio files or samples". Nuestros SFX se envian al navegador como archivos de audio individuales dentro de un paquete de juego, combinados con otros elementos de audio y visuales del producto final, pero tecnicamente accesibles como archivos aislados por cualquiera que inspeccione la red del navegador. Es esta forma de distribucion la que la clausula pretende prohibir, o se refiere unicamente a la venta o publicacion de los SFX como libreria de sonidos independiente?

2. La Prohibited Use Policy prohibe "operating or facilitating real-money gambling". Nuestro uso es generar efectos de sonido de ambiente para un videojuego de casino que eventualmente podria activarse con dinero real en plataformas de terceros con licencia de juego. Consideran que esto cae dentro de la prohibicion, o la prohibicion se dirige a usos como generar contenido de voz para operar directamente servicios de apuestas, marketing de apuestas o prestamos predatorios?

Agradeceriamos una respuesta por escrito que podamos conservar como registro de cumplimiento antes de activar el juego con dinero real.

Gracias,
Equipo Croakmancer / Toadally Miscast

### Correo a Meshy (support@meshy.ai)

Asunto: Aclaracion sobre terminos de nano-banana-pro (Gemini) y marcas de agua en Customer Output

Cuerpo:
Hola equipo de Meshy,

Somos un estudio que desarrolla un juego de slot (tragamonedas) en formato web/HTML5 para la plataforma Stake Engine, actualmente en revision, sin aprobacion aun para operar con dinero real. Generamos arte con el modelo nano-banana-pro mediante la API de Meshy en un plan Pro o superior, y luego reescalamos esas imagenes con la herramienta de codigo abierto Real-ESRGAN ncnn Vulkan antes de integrarlas al juego.

Tenemos dos preguntas:

1. La seccion 2.7 de los Terminos de Servicio menciona que los Third-Party Products incorporados al servicio estan sujetos a sus propios terminos, que Meshy puede trasladarnos. Para el modelo nano-banana-pro, que corresponde a un modelo de imagenes de Google Gemini, existen terminos adicionales de Google que se apliquen directamente a nuestro uso del Customer Output, o el contrato de Meshy (incluyendo la propiedad del Output en plan de pago segun la seccion 3.2) es el unico marco contractual relevante para nosotros como clientes de la API?

2. La seccion 2.4 menciona que el Customer Output puede incluir metadatos o marcas de agua digitales que identifiquen el contenido como generado por IA, y que no debemos removerlas. Podrian confirmar si las imagenes generadas con nano-banana-pro a traves de su API incluyen ese tipo de marca, y si un proceso de reescalado de resolucion con una herramienta externa como Real-ESRGAN puede alterarla o eliminarla sin que ello constituya un incumplimiento de esa clausula?

Agradeceriamos una respuesta por escrito para nuestro registro de cumplimiento antes de activar el juego con dinero real.

Gracias,
Equipo Croakmancer / Toadally Miscast

## 8. Listado de fuentes consultadas (URL, fecha de verificacion 2026-11-25)

- https://elevenlabs.io/terms-of-use (actualizado 09 octubre 2026)
- https://elevenlabs.io/use-policy (actualizado 09 octubre 2026)
- https://elevenlabs.io/creative-terms (actualizado 09 octubre 2026, incluye Exhibit 4 Sound Effects)
- https://elevenlabs.io/enterprise-eula
- https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform
- https://elevenlabs.io/docs/help-center/account/general/what-happens-to-my-content-after-my-subscription-ends
- https://elevenlabs.io/pricing
- https://elevenlabs.io/sound-effects/library
- https://www.meshy.ai/terms-of-use (actualizado 19 septiembre 2026)
- https://www.meshy.ai/pricing
- https://help.meshy.ai/en/articles/10137554-what-is-the-ownership-of-the-generated-models
- https://help.meshy.ai/en/articles/9992001-can-i-use-meshy-assets-commercially-license-copyright-explained
- https://help.meshy.ai/en/articles/16102098-can-i-use-meshy-assets-commercially
- https://docs.meshy.ai/en/api/text-to-image
- https://www.meshy.ai/game-submission-terms
- https://aistudio.google.com/docs/terms (terminos adicionales de la API de Gemini de Google, referencia externa citada por Meshy de forma general en 2.7, no confirmada como aplicada especificamente a nano-banana-pro)
- https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/blob/master/LICENSE y https://raw.githubusercontent.com/xinntao/Real-ESRGAN-ncnn-vulkan/master/LICENSE (texto completo obtenido)
- https://stake-engine.com/docs/terms
- https://stake-engine.com/docs/faq
- https://stake-engine.com/docs/approval-guidelines

Paginas que no se intentaron extraer de forma integra por no ser necesarias para responder las preguntas planteadas, o que se citan unicamente como referencia secundaria no oficial, se marcan explicitamente como tales en el cuerpo del texto; no se incluyo ninguna afirmacion basada en una pagina que no pudiera recuperarse.

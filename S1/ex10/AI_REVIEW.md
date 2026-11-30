# Ejercicio 10 · Revisión de código con IA

Revisión realizada con ChatGPT sobre `main` en el commit `a7ce6e2`, después del pull. El [README de S1](S1/README.md) sirvió como referencia para el comportamiento esperado.

## Prompts utilizados

### 1. Revisión de código

> Revisa el código de mi repositorio para el ejercicio 10 de SCAV. Usa la versión actual de `main` después del pull y el `README.md` de `S1` para entender el comportamiento esperado. Revisa `ColorTranslator`, `DCT`, `MiniJPEG` y `DWT`. Para cada sugerencia, indica el archivo y el método, explica el problema con un ejemplo cuando puedas reproducirlo y distingue los errores de las mejoras opcionales. Propón qué sugerencias aceptar o rechazar y explica por qué según el alcance de la práctica. En este paso, no modifiques el código.

### 2. Pruebas y entrega

> Genera pruebas con pytest para cada método de `ColorTranslator`, `DCT`, `MiniJPEG` y `DWT`. Usa datos pequeños con resultados esperados conocidos y simula la llamada a FFmpeg en la prueba de `resize`. Haz el cambio mínimo para que importar `first_seminar.py` no ejecute las demos. Ejecuta `python -m pytest` desde la raíz. Si alguna prueba falla, explica si la causa está en el código del equipo, en la prueba generada por la IA o en el entorno. Crea `AI_REVIEW.md` en la raíz con los dos prompts literales, una tabla de sugerencias aceptadas o rechazadas con su motivo y el resultado real de pytest. Marca las decisiones como propuestas para que podamos validarlas antes de entregar.

## Decisiones propuestas

El equipo debe validar estas decisiones antes de la entrega. «Aceptada como hallazgo» indica que se confirma el error y se deja su corrección pendiente.

| Sugerencia de la IA | Decisión propuesta | Motivo |
|---|---|---|
| Proteger las demos de los ejercicios 8 y 9 con `if __name__ == "__main__":`. [Demo de S1](S1/first_seminar.py#L219) | Aceptada y aplicada | Importar desde la raíz ejecutaba la demo y lanzaba `FileNotFoundError` al abrir `kodim23.png`. El cambio permite que pytest importe las clases y conserva la ejecución directa del script. |
| Convertir los bloques a un tipo con signo antes de restar 128. [MiniJPEG.encode](S1/first_seminar.py#L104) | Aceptada como hallazgo | Un bloque negro `uint8` produce un coeficiente DC cuantizado de 64 cuando debería ser −64. Se incluyó una prueba de regresión marcada como fallo esperado. `process_image` evita el problema porque convierte el bloque a `float`. |
| Propagar los errores de FFmpeg con `check=True`. [ColorTranslator.resize](S1/first_seminar.py#L31) | Aceptada como hallazgo | Con un archivo de entrada inexistente, FFmpeg falla y `resize` devuelve `None`, igual que cuando tiene éxito. La prueba unitaria comprueba los argumentos de la llamada con un sustituto de `subprocess.run`. |
| Imponer un rango explícito para el factor de calidad. [DCT.quantization_table](S1/first_seminar.py#L89) | Rechazada para esta entrega | El valor 0 causa una división por cero y 101 da la misma tabla que 100. Los valores de la práctica (10, 50 y 90) funcionan. Imponer un rango requiere acordar el contrato del método. |
| Añadir relleno para imágenes con dimensiones que no son múltiplos de 8. [MiniJPEG.process_image](S1/first_seminar.py#L116) | Rechazada para esta entrega | Una matriz de 8 × 10 falla en el bloque parcial. El experimento usa una imagen de 768 × 512 y el README explica por qué no necesita relleno. El soporte general requeriría elegir cómo rellenar y recortar los bordes. |
| Comprobar que las imágenes tengan la misma forma. [MiniJPEG.psnr](S1/first_seminar.py#L132) | Aceptada como hallazgo | Dos matrices de ceros de 1 × 2 y 2 × 2 devuelven `inf` porque NumPy expande la primera. Ese resultado puede confundirse con una coincidencia exacta. |
| Guardar las dimensiones originales en los coeficientes DWT para recuperar tamaños impares. [DWT.encode y DWT.decode](S1/first_seminar.py#L141) | Rechazada para esta entrega | Una matriz de 3 × 5 se reconstruye como 4 × 6. El experimento usa dimensiones pares y añadir metadatos cambiaría el formato de coeficientes que consume la demo. |

## Ejecución de las pruebas

Los [tests](tests/test_first_seminar.py) cubren los 18 métodos de las cuatro clases. Usan matrices pequeñas y resultados esperados conocidos. La prueba de `resize` simula la llamada a FFmpeg, por lo que la suite puede ejecutarse sin ese programa.

Dependencias en un entorno de Python activo. Ejecutar desde la raíz del repositorio.

```bash
python -m pip install pytest numpy scipy Pillow PyWavelets matplotlib
python -m pytest -rx
```

Resultado observado con Python 3.12.14 y pytest 9.2.0: **34 pruebas pasaron y 1 obtuvo el fallo esperado (`xfail`)**. La ejecución terminó con código de salida 0.

### ¿De quién es el fallo?

- **Código del equipo.** `test_minijpeg_encode_black_uint8_block` comprueba el desplazamiento documentado para un bloque negro. La resta desborda en `uint8` y el valor intermedio pasa a 128 en lugar de −128. Al ejecutar `python -m pytest --runxfail -k encode_black_uint8_block`, se reprodujo el fallo: el código devolvió `[(64, 1), (0, 63)]` y la prueba esperaba `[(-64, 1), (0, 63)]`. El mismo bloque en `float` pasa. La marca `xfail(strict=True)` deja el problema visible y avisará si el test empieza a pasar.
- **Ejemplo de una expectativa incorrecta de la IA.** Exigir que el rojo vuelva exactamente a `(255, 0, 0)` después de RGB → YUV → RGB contradiría el redondeo que documenta el README. La prueba comprueba el resultado esperado `(255, 1, 0)`. No se observó un fallo atribuible a los tests generados en la ejecución final.
- **Entorno.** La instalación inicial de Python carecía de dependencias necesarias. La ejecución registrada se hizo en un entorno virtual con pytest y las bibliotecas del módulo instaladas.

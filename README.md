<div align="center">

# 🛡️ Detección de ataques, conmutación por error y sobrecarga de rendimiento de ModSecurity con OWASP CRS en proxies inversos redundantes

**Evaluación experimental de un WAF de código abierto en dos proxies Nginx redundantes con Keepalived (VRRP)**

![Nginx](https://img.shields.io/badge/Nginx-1.22.1-009639?logo=nginx&logoColor=white)
![ModSecurity](https://img.shields.io/badge/ModSecurity-3.0.9-D22128)
![OWASP CRS](https://img.shields.io/badge/OWASP_CRS-3.3.4-000000?logo=owasp&logoColor=white)
![Keepalived](https://img.shields.io/badge/Keepalived-2.2.7-blue)
![Debian](https://img.shields.io/badge/Debian-12-A81D33?logo=debian&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![VirtualBox](https://img.shields.io/badge/VirtualBox-7-183A61?logo=virtualbox&logoColor=white)

Curso **Seguridad de Tecnologías de Información** · Universidad Privada de Tacna · Ingeniería de Sistemas · 2026-II
Docente: Dr. Renzo Alberto Taco Coayla

🌐 **[Sitio del proyecto](https://seguridad-de-ti.github.io/nginx-modsecurity-ha-waf/)** · 📄 **[Artículo (PDF)](docs/articulo-imrd.pdf)**

</div>

---

## 📌 ¿De qué trata?

El artículo, en formato IMRD (introducción, métodos, resultados y discusión), responde a tres preguntas:

1. **P1** ¿Qué proporción de ataques web bloquea ModSecurity con CRS en PL1 y con qué tasa de falsos positivos?
2. **P2** ¿Cuánto tarda un par de proxies con VRRP en restablecer el servicio protegido tras la falla del nodo principal?
3. **P3** ¿Cuánto rendimiento cuesta la inspección frente al mismo proxy sin WAF?

Un laboratorio de **3 máquinas virtuales** que protege una aplicación web y mantiene el servicio ante la caída de un nodo:

- 🧱 **WAF**: Nginx + ModSecurity v3 + OWASP CRS (Paranoia Level 1) en dos proxies inversos
- 🔁 **Alta disponibilidad**: Keepalived (VRRP unicast) mueve la IP virtual al proxy de respaldo si el principal falla
- 📊 **Evaluación automatizada**: un script en Python repite cientos de veces las pruebas de seguridad, disponibilidad y rendimiento y calcula los indicadores con intervalos de confianza del 95 %

## 🏗️ Arquitectura

```mermaid
flowchart LR
    C[👤 Cliente<br/>Windows] -->|HTTP 80| V((VIP<br/>192.168.56.100))
    V --> P1[🧱 VM1 · MASTER<br/>Nginx + WAF]
    V -.-> P2[🧱 VM2 · BACKUP<br/>Nginx + WAF]
    P1 <-.->|VRRP| P2
    P1 -->|8001 / 8002| A[📦 VM3<br/>Backend]
    P2 -->|8001 / 8002| A
```

Solo un proxy atiende la VIP a la vez; ambos tienen el WAF activo y la misma configuración.

### 🖥️ Máquinas virtuales

| VM | IP | vCPU | RAM | Función |
| :-- | :-- | :-: | :-: | :-- |
| `VM1-Master` | 192.168.56.11 | 2 | 1,5 GB | Proxy activo: Nginx, ModSecurity, CRS, Keepalived (prioridad 150) |
| `VM2-Backup` | 192.168.56.12 | 1 | 1,5 GB | Proxy de respaldo con los mismos controles (prioridad 100) |
| `VM3-Backend` | 192.168.56.13 | 1 | 1 GB | Aplicación web en dos instancias (puertos 8001 y 8002) |
| **VIP** | 192.168.56.100 | — | — | IP del servicio, atendida por el proxy activo |

### 🔌 Escenarios de prueba

| Puerto | Escenario | Uso |
| :-: | :-- | :-- |
| `80` | **E1** · con WAF | Servicio protegido |
| `8080` | **E0** · sin WAF | Línea base para comparar (solo laboratorio) |

## 🧪 Instrumentos de medición

| Ficha | Dimensión | Diseño |
| :-- | :-- | :-- |
| **FT-SEG-01** | Seguridad | 773 casos (473 ataques SQLi, XSS, LFI y RCE de SecLists + 300 benignos) enviados a E0 y E1 |
| **FT-HA-02** | Alta disponibilidad | 60 ensayos: 30 apagados abruptos de VM1 y 30 desconexiones de su red, sondeo cada 100 ms |
| **FT-REN-03** | Rendimiento | 120 ejecuciones de 20 s con `hey`: 3 niveles de concurrencia × E0/E1 × 20 repeticiones |

## 📊 Resultados

| Indicador | Meta | Resultado | Veredicto |
| :-- | :-: | :-: | :-: |
| 🎯 Ataques bloqueados (TPR) | ≥ 90 % | **79,3 %** (IC 95 %: 75,4 – 82,7) | 🔴 Insuficiente |
| ✅ Falsos positivos (FPR) | ≤ 1 % | **0,33 %** | 🟢 Excelente |
| ⚡ Failover medio | ≤ 5 s | **3,45 s** (mediana 3,0 s) · 100 % restablecidos | 🟡 Aceptable |
| 📉 Pérdida de solicitudes (RLR) | ≤ 10 % | **4,94 %** | 🟢 Excelente |
| ⏱️ Sobrecarga de RPS del WAF | ≤ 30 % | **57 %** · 0 % errores | 🔴 Insuficiente |

- **Seguridad:** 100 % en inyección de comandos y 98,9 % en XSS; SQLi (49,6 %) y LFI (74,8 %) concentran los ataques no bloqueados.
- **Alta disponibilidad:** VM2 asumió el servicio en los 60 ensayos; apagar VM1 o desconectar su red no difiere significativamente (Mann-Whitney, p = 0,24).
- **Rendimiento:** con WAF el sistema se satura en ~600 RPS frente a ~1900 RPS sin WAF.

## 📂 Contenido del repositorio

Este repositorio publica el sitio del proyecto con **GitHub Pages**.

```
index.html           sitio del proyecto (una sola página)
articulo/            fuente del artículo (HTML), figuras y scripts que las generan
assets/              estilos, scripts, favicon y gráficos de resultados
docs/                documentos en PDF y referencias (.ris)
files/               script de pruebas y datos comprimidos
```

### 📄 Documentos

Cada tarjeta del sitio se activa automáticamente al subir su archivo con este nombre:

| Documento | Archivo |
| :-- | :-- |
| Artículo científico (IMRD) | `docs/articulo-imrd.pdf` |
| Diapositivas | `docs/diapositivas.pdf` |
| Manual de despliegue | `docs/manual-despliegue.pdf` |
| Manual de usuario | `docs/manual-usuario.pdf` |
| Instrumentos de medición | `docs/instrumentos-medicion.pdf` |
| Informe de ejecución | `docs/informe-ejecucion.pdf` |
| Referencias | `docs/referencias.ris` |
| Script de pruebas y corpus | `files/waf_bench.zip` |
| Datos crudos y resultados | `files/datos-resultados.zip` |

Para ver el sitio en local: `python -m http.server 8000` y abrir `http://localhost:8000`.

### 🧾 Regenerar el artículo

```bash
python articulo/generar_figuras.py   # figuras y cifras desde files/datos-resultados.zip
python articulo/construir_pdf.py     # docs/articulo-imrd.pdf con Chrome o Edge
```

## ⚠️ Limitaciones

- Un solo equipo físico ejecuta las tres VM y el generador de carga: si se apaga, se pierde todo el laboratorio
- La alta disponibilidad cubre solo la capa proxy; el backend no es redundante
- Solo se evaluó Paranoia Level 1 del CRS; el laboratorio usa HTTP sin TLS

## 👥 Integrantes

| Nombre | Código |
| :-- | :-: |
| Calizaya Ladera, Andy Michael | 2022074258 |
| Camac Melendez, Cesar Nikolas | 2022074262 |
| Castillo Mamani, Diego Fernando | 2022073895 |
| Colque Ponce, Sergio Alberto | 2022073503 |
| Ancco Suaña, Bruno Enrique | 2023077472 |

---

<div align="center">
<sub>Universidad Privada de Tacna · Tacna, Perú · 2026-II</sub>
</div>

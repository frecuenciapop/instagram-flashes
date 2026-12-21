import os
import sys
import time
import subprocess

subprocess.check_call([sys.executable, "-m", "pip", "install", "gdown", "requests", "-q"])
import gdown
import requests

META_TOKEN = os.environ["META_TOKEN"]
REPO = os.environ["GITHUB_REPOSITORY"]
GH_TOKEN = os.environ["GITHUB_TOKEN"]

GH_API = "https://" + "api." + "github.com"
FB_API = "https://" + "graph." + "facebook.com" + "/v21.0"

print("1. Descargando Flash 1 desde Google Drive...")
gdown.download_folder(id="1d2ySB8F-yniWRIhre2VhroastHdZ4FBl", output="descargas", quiet=True, use_cookies=False)
flash_path = "descargas/Flash 1.mp3"

if not os.path.exists(flash_path):
    raise FileNotFoundError("No se encontró Flash 1.mp3 en Drive")

print("2. Generando Reel vertical con onda dorada (FFmpeg)...")
cmd_ffmpeg = [
    "ffmpeg", "-y",
    "-loop", "1", "-i", "fondo.jpg",
    "-i", "notipop.mp3",
    "-i", flash_path,
    "-i", "cierre.mp3",
    "-filter_complex",
    "[1:a][2:a][3:a]concat=n=3:v=0:a=1[aud];"
    "[aud]asplit=2[a_out][a_wave];"
    "[a_wave]showwaves=s=860x220:mode=cline:colors=#D4AF37:rate=30[waves];"
    "[0:v]scale=1080:1920[bg];"
    "[bg][waves]overlay=(W-w)/2:1180:shortest=1[v_out]",
    "-map", "[v_out]", "-map", "[a_out]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    "reel_diario.mp4"
]
subprocess.run(cmd_ffmpeg, check=True)

print("3. Subiendo video temporal a GitHub Release para que Meta lo lea...")
headers_gh = {"Authorization": f"token {GH_TOKEN}", "Accept": "application/vnd.github.v3+json"}
rel = requests.post(f"{GH_API}/repos/{REPO}/releases", headers=headers_gh, json={"tag_name": f"reel-{int(time.time())}", "name": "Reel Diario"}).json()
upload_url = rel["upload_url"].split("{")[0]
with open("reel_diario.mp4", "rb") as f:
    asset = requests.post(f"{upload_url}?name=reel_diario.mp4", headers={"Authorization": f"token {GH_TOKEN}", "Content-Type": "video/mp4"}, data=f).json()
video_url = asset["browser_download_url"]

print("4. Obteniendo ID de Instagram y publicando Reel...")
pages = requests.get(f"{FB_API}/me/accounts?fields=instagram_business_account&access_token={META_TOKEN}").json()
ig_id = None
for p in pages.get("data", []):
    if "instagram_business_account" in p:
        ig_id = p["instagram_business_account"]["id"]
        break

if not ig_id:
    raise RuntimeError(f"No se encontró cuenta de Instagram vinculada: {pages}")

caption = (
    "📰 NOTI POP | El Flash de Frecuencia Pop\n\n"
    "📻 Escuchanos en vivo las 24 hs con los mejores clásicos del Pop & Rock nacional e internacional.\n"
    "🌐 frecuenciapop.com.ar\n\n"
    "#FrecuenciaPop #NotiPop #RadioOnline #Noticias #TuMejorMomento"
)

contenedor = requests.post(
    f"{FB_API}/{ig_id}/media",
    data={"media_type": "REELS", "video_url": video_url, "caption": caption, "access_token": META_TOKEN}
).json()
creation_id = contenedor["id"]

for _ in range(20):
    time.sleep(10)
    status = requests.get(f"{FB_API}/{creation_id}?fields=status_code&access_token={META_TOKEN}").json()
    if status.get("status_code") == "FINISHED":
        break

pub = requests.post(
    f"{FB_API}/{ig_id}/media_publish",
    data={"creation_id": creation_id, "access_token": META_TOKEN}
).json()

requests.delete(f"{GH_API}/repos/{REPO}/releases/{rel['id']}", headers=headers_gh)
print("¡Reel publicado con éxito en Instagram! ID:", pub)

# Student B - run from the project root: EventManager-Pair01-Test
$Backend = "http://100.111.223.65:8000"
$Image   = "linasahour/eventmanager-frontend:latest"

function Save($path, $text) {
    $full = Join-Path (Get-Location).Path $path
    New-Item -ItemType Directory -Force (Split-Path $full) | Out-Null
    [IO.File]::WriteAllText($full, $text, (New-Object Text.UTF8Encoding($false)))
}
function Check($step) {
    if ($LASTEXITCODE -ne 0) { Write-Host "ECHEC : $step" -ForegroundColor Red; exit 1 }
    Write-Host "OK : $step" -ForegroundColor Green
}

if (-not (Test-Path "frontend/public/index.html")) { Write-Host "Lance le script depuis la racine du projet." -ForegroundColor Red; exit 1 }
if ((git branch --show-current) -ne "feature/iac-frontend") { git checkout feature/iac-frontend; Check "checkout" }

# 1. nginx with proxy to Student A backend
$nginx = @'
pid /tmp/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    client_body_temp_path /tmp/client_temp;
    proxy_temp_path /tmp/proxy_temp;
    fastcgi_temp_path /tmp/fastcgi_temp;
    uwsgi_temp_path /tmp/uwsgi_temp;
    scgi_temp_path /tmp/scgi_temp;

    access_log /dev/stdout;
    error_log /dev/stderr;

    server {
        listen 8080;
        server_name localhost;
        root /usr/share/nginx/html;
        index index.html;

        location /events/ {
            proxy_pass __BACKEND__;
            proxy_set_header Host $http_host;
        }

        location /participants/ {
            proxy_pass __BACKEND__;
            proxy_set_header Host $http_host;
        }

        location / {
            try_files $uri $uri/ /index.html;
        }
    }
}
'@
Save "frontend/nginx.conf" $nginx.Replace("__BACKEND__", $Backend)

# 2. event details without innerHTML (XSS fix)
Save "frontend/public/event-details.html" @'
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Event Details</title>
<style>
body{font-family:Arial;margin:40px;background:#f4f6f8}
.card{background:white;padding:20px;border-radius:8px;max-width:600px}
a{color:#245b50}
</style>
</head>
<body>
<h1>Event Details</h1>
<div class="card" id="details">Loading...</div>
<h2>Participants</h2>
<div id="participants">Participant list is not available yet.</div>
<p><a href="index.html">Back to events</a></p>
<script>
function add(parent,tag,text){
 const el=document.createElement(tag);
 el.textContent=text;
 parent.appendChild(el);
}
async function load(){
 const box=document.getElementById('details');
 const id=new URLSearchParams(location.search).get('id');
 if(!id){box.textContent='Event ID is missing.';return;}
 const r=await fetch('/events/'+encodeURIComponent(id));
 if(!r.ok){box.textContent='Event not found.';return;}
 const e=await r.json();
 box.textContent='';
 add(box,'h2',e.title);
 add(box,'p',e.description||'');
 add(box,'p','Date: '+e.date);
 add(box,'p','Location: '+e.location);
 add(box,'p','Capacity: '+e.capacity);
 const list=document.getElementById('participants');
 const p=await fetch('/events/'+encodeURIComponent(id)+'/participants');
 if(p.ok){
  const people=await p.json();
  list.textContent='';
  people.forEach(x=>add(list,'p',x.name));
 }else{
  list.textContent='The backend participants-by-event endpoint still needs to be added.';
 }
}
load();
</script>
</body>
</html>
'@

# 3. Selenium test
Save "tests/test_e2e_selenium.py" @'
from datetime import date, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def test_create_event_e2e():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)

    try:
        driver.get("http://localhost:8080/index.html")
        assert "Event Manager" in driver.title

        driver.get("http://localhost:8080/create-event.html")
        driver.find_element(By.ID, "title").send_keys("Selenium Test Event")
        driver.find_element(By.ID, "description").send_keys("E2E test")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "date"),
            (date.today() + timedelta(days=10)).isoformat(),
        )
        driver.find_element(By.ID, "location").send_keys("Constantine")
        driver.find_element(By.ID, "capacity").send_keys("50")
        driver.find_element(By.ID, "submit-btn").click()

        WebDriverWait(driver, 10).until(EC.url_contains("event-details.html?id="))
        assert "Event Details" in driver.title
    finally:
        driver.quit()
'@

# 4. Ansible playbooks
Save "playbooks/configure_nginx.yml" @'
- name: Configure Nginx
  hosts: localhost
  connection: local
  become: true
  tasks:
    - name: Copy Nginx configuration
      copy:
        src: ../frontend/nginx.conf
        dest: /etc/nginx/nginx.conf
        mode: "0644"
'@

$seed = @'
- name: Seed initial event
  hosts: localhost
  connection: local
  tasks:
    - name: Insert initial event through backend API
      uri:
        url: __BACKEND__/events/
        method: POST
        body_format: json
        body:
          title: "Initial Event"
          description: "Event created by Ansible"
          date: "2027-01-15"
          location: "Constantine"
          capacity: 100
        status_code: 201
'@
Save "playbooks/seed_database.yml" $seed.Replace("__BACKEND__", $Backend)

# 5. Terraform: image name and outputs
$vars = "modules/frontend/variables.tf"
Save $vars (Get-Content $vars -Raw).Replace("douaazaatout/eventmanager-frontend", "linasahour/eventmanager-frontend")
if (-not (Test-Path "modules/frontend/outputs.tf")) {
    Save "modules/frontend/outputs.tf" @'
output "frontend_service_name" {
  value = kubernetes_service.frontend.metadata[0].name
}
'@
}

# 6. Build, run, push
docker build -t $Image ./frontend; Check "docker build"
docker rm -f front-test 2>$null | Out-Null
docker run -d --name front-test -p 8080:8080 $Image; Check "docker run"
Start-Sleep -Seconds 5
if ((docker inspect -f "{{.State.Running}}" front-test) -ne "true") { docker logs front-test; Write-Host "ECHEC : conteneur arrete" -ForegroundColor Red; exit 1 }
docker push $Image; Check "docker push"

# 7. Test (needs Student A backend running)
curl.exe --fail --silent --max-time 10 "$Backend/events/" | Out-Null
Check "backend de A accessible ($Backend)"
python -m pip install selenium pytest; Check "pip install"
python -m pytest tests/test_e2e_selenium.py -v; Check "test Selenium"

# 8. Terraform checks
terraform fmt -recursive modules/frontend; Check "terraform fmt"
terraform init; Check "terraform init"
terraform validate; Check "terraform validate"
tfsec .; Check "tfsec"

# 9. Commit and push
git add frontend playbooks tests/test_e2e_selenium.py modules/frontend
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -m "Fix frontend proxy, tests and image name"; Check "git commit" }
git push origin feature/iac-frontend; Check "git push"

Write-Host "TERMINE. Ouvre la Pull Request :" -ForegroundColor Cyan
Write-Host "https://github.com/1enaa/EventManager-Pair01-Test/compare/main...feature/iac-frontend"

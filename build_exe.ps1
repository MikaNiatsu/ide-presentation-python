$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
 $entry = Join-Path $PSScriptRoot "app\main.py"
 $icon = Join-Path $PSScriptRoot "icon.ico"
 $dist = Join-Path $PSScriptRoot "dist"
 $build = Join-Path $PSScriptRoot "build"
 $site = Join-Path $PSScriptRoot "venv\Lib\site-packages"
 $qtBase = Join-Path $site "PyQt6\Qt6"
 $qtResources = Join-Path $qtBase "resources"
 $qtTranslations = Join-Path $qtBase "translations"
 $qtPlugins = Join-Path $qtBase "plugins"
 $qtBin = Join-Path $qtBase "bin"

 if (Test-Path $dist) { Remove-Item $dist -Recurse -Force }
 if (Test-Path $build) { Remove-Item $build -Recurse -Force }

 $args = @(
   "-m", "PyInstaller",
   "--name", "PS-IDE",
   "--onefile",
   "--noconsole",
   "--icon", $icon,
  "--hidden-import", "PyQt6.QtWebEngineWidgets",
  "--hidden-import", "PyQt6.QtWebEngineCore"
 )

 # Recolectar binarios y datos de PyQt6 (incluye DLLs necesarios)
 $args += @("--collect-binaries", "PyQt6")
 $args += @("--collect-data", "PyQt6")
 $args += @("--collect-submodules", "PyQt6.QtWebEngineWidgets")
 $args += @("--collect-submodules", "PyQt6.QtWebEngineCore")

 if (Test-Path $qtResources) { $args += @("--add-data", "$qtResources;PyQt6/Qt6/resources") }
 if (Test-Path $qtTranslations) { $args += @("--add-data", "$qtTranslations;PyQt6/Qt6/translations") }
 if (Test-Path $qtPlugins) { $args += @("--add-data", "$qtPlugins;PyQt6/Qt6/plugins") }
 if (Test-Path $qtBin) { $args += @("--add-data", "$qtBin;PyQt6/Qt6/bin") }

 & $venvPython $args $entry
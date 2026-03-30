$maquinas = @("BLLNIQCPM01","BLLNIQCPM02","BOGDRPCPM03","BLLNIQPSM01","BLLNIQPSM02","BOGDRPPSM03","BLLNIQADAUDIT01","BLLNIQSN01")
$resultados = @()
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

foreach ($maquina in $maquinas) {
    try {
        ####### Ultimo Reinicio
        $os = Get-WmiObject -Class Win32_OperatingSystem -ComputerName $maquina -ErrorAction Stop
        $lastBootUp = $os.LastBootUpTime
        $lastBootUp = [Management.ManagementDateTimeConverter]::ToDateTime($lastBootUp)
        
        $resultados += [PSCustomObject]@{
            Timestamp = $timestamp
            Maquina = $maquina
            Metrica = "Ultimo Reinicio"
            Valor = $lastBootUp
        }
        
        ####### Validacion CPU
        $cpu = (Get-WmiObject -ComputerName $maquina -Class win32_processor -ErrorAction Stop | Measure-Object -Property LoadPercentage -Average | Select-Object Average).Average
        
        $resultados += [PSCustomObject]@{
            Timestamp = $timestamp
            Maquina = $maquina
            Metrica = "CPU"
            Valor = "$cpu%"
        }
        
        ####### Validacion Memoria
        $memory = Get-WmiObject -ComputerName $maquina -Class win32_operatingsystem -ErrorAction Stop
        $Memory1 = ((($memory.TotalVisibleMemorySize - $memory.FreePhysicalMemory)*100)/ $memory.TotalVisibleMemorySize) 
        $memoryRound = [math]::Round($Memory1)
        
        $resultados += [PSCustomObject]@{
            Timestamp = $timestamp
            Maquina = $maquina
            Metrica = "Memoria RAM"
            Valor = "$memoryRound%"
        }
        
        ####### Validacion Discos
        $disks = Get-WmiObject Win32_LogicalDisk -ComputerName $maquina -ErrorAction Stop
        foreach ($disk in $disks) {
            if ($disk.DriveType -eq 3) {
                $diskSize = [Math]::Round($disk.Size / 1GB, 2)
                $freeSpace = [Math]::Round($disk.FreeSpace / 1GB, 2)
                $usedSpace = [Math]::Round(($diskSize - $freeSpace) / $diskSize * 100, 2)
                
                $resultados += [PSCustomObject]@{
                    Timestamp = $timestamp
                    Maquina = $maquina
                    Metrica = "Disco ($($disk.DeviceID))"
                    Valor = "$usedSpace%"
                }
            }
        }
        Write-Host "Procesada: $maquina"
    }
    catch {
        Write-Host "Error en $maquina : $_" -ForegroundColor Red
        $resultados += [PSCustomObject]@{
            Timestamp = $timestamp
            Maquina = $maquina
            Metrica = "Error"
            Valor = $_.Exception.Message
        }
    }
}

# Exportar a CSV con acumulación de datos
$csvPath = "$PSScriptRoot\recursos.csv"

# Si el archivo existe, cargar datos anteriores
if (Test-Path $csvPath) {
    $datosAnteriores = Import-Csv -Path $csvPath -Delimiter ";"
    $resultados = @($datosAnteriores) + @($resultados)
}

# Exportar todos los datos (anteriores + nuevos)
$resultados | Export-Csv -Path $csvPath -NoTypeInformation -Encoding UTF8 -Delimiter ";" -Force
Write-Host "`nArchivo CSV actualizado: $csvPath" -ForegroundColor Green
Write-Host "Total de registros: $($resultados.Count)" -ForegroundColor Green
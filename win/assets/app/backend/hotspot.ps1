# WiFi hotspot backend for Windows. ASCII-only, match adapters by description/GUID.
# Usage: powershell -ExecutionPolicy Bypass -File hotspot.ps1 <action> [args]
# Actions: status | start <ssid> <key> | stop | clients | traffic | dns <on|off> | block <ip> | unblock <ip>
$ErrorActionPreference = 'Continue'

# Force UTF-8 on stdout/stdin so the Node side decodes Chinese messages correctly
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding  = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)

function Out-Json($obj) {
  # Escape non-ASCII as \uXXXX so the JSON boundary is pure ASCII regardless of console codepage
  $json = $obj | ConvertTo-Json -Depth 6 -Compress
  $sb = New-Object System.Text.StringBuilder
  foreach ($ch in $json.ToCharArray()) {
    if ([int]$ch -gt 127) {
      [void]$sb.Append('\u' + ('{0:X4}' -f [int]$ch))
    } else {
      [void]$sb.Append($ch)
    }
  }
  $sb.ToString()
}

function Get-HostedAdapter {
  Get-NetAdapter -IncludeHidden -ErrorAction SilentlyContinue |
    Where-Object { $_.InterfaceDescription -match 'Hosted Network Virtual Adapter' } |
    Select-Object -First 1
}

function Get-UplinkAdapter {
  $routes = Get-NetRoute -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.DestinationPrefix -eq '0.0.0.0/0' -and $_.NextHop -ne '0.0.0.0' }
  $up = $routes | Select-Object -First 1
  if ($up) {
    Get-NetAdapter -IncludeHidden -ErrorAction SilentlyContinue |
      Where-Object { $_.InterfaceIndex -eq $up.InterfaceIndex } | Select-Object -First 1
  } else {
    Get-NetAdapter -IncludeHidden -ErrorAction SilentlyContinue |
      Where-Object { $_.Status -eq 'Up' -and $_.InterfaceDescription -notmatch 'Hosted|Virtual|WLAN|Wi-Fi' } |
      Select-Object -First 1
  }
}

function Get-IcsMap {
  $map = @{}
  try {
    regsvr32 /s hnetcfg.dll
    $ns = New-Object -ComObject HNetCfg.HNetShare
    foreach ($item in @($ns.EnumEveryConnection)) {
      $pr = $ns.NetConnectionProps.Invoke($item)
      $cfg = $ns.INetSharingConfigurationForINetConnection.Invoke($item)
      $map[$pr.Guid.ToLower()] = [pscustomobject]@{
        Guid    = $pr.Guid
        Name    = $pr.Name
        Status  = $pr.Status
        Enabled = [bool]$cfg.SharingEnabled
        Type    = $cfg.SharingConnectionType
        Config  = $cfg
      }
    }
  } catch {
    $map['__error'] = $_.Exception.Message
  }
  return $map
}

function Disable-AllIcs($ns) {
  foreach ($method in @('EnumPublicConnections','EnumPrivateConnections')) {
    try {
      foreach ($item in @($ns.$method.Invoke(0))) {
        $cfg = $ns.INetSharingConfigurationForINetConnection.Invoke($item)
        $cfg.DisableSharing()
      }
    } catch {}
  }
}

function Read-HostedStatus {
  $raw = (& netsh wlan show hostednetwork) -join "`n"
  $res = [pscustomobject]@{ Running = $false; Ssid = ''; Bssid = ''; Channel = ''; Clients = 0; Mode = ''; Raw = $raw }
  foreach ($line in ($raw -split "`n")) {
    if ($line -match 'Status\s*:\s*(.+)') { $res.Running = ($Matches[1].Trim() -eq 'Started') }
    elseif ($line -match 'SSID name\s*:\s*(.+)') { $res.Ssid = $Matches[1].Trim().Trim('"') }
    elseif ($line -match 'BSSID\s*:\s*(.+)') { $res.Bssid = $Matches[1].Trim() }
    elseif ($line -match 'Channel\s*:\s*(.+)') { $res.Channel = $Matches[1].Trim() }
    elseif ($line -match 'Number of clients\s*:\s*(.+)') { $res.Clients = [int]$Matches[1].Trim() }
    elseif ($line -match 'Mode\s*:\s*(.+)') { $res.Mode = $Matches[1].Trim() }
  }
  return $res
}

$action = $args[0]

switch ($action) {

  'status' {
    $h = Get-HostedAdapter
    $st = Read-HostedStatus
    $uplink = Get-UplinkAdapter
    $ics = Get-IcsMap
    $pubEn = $false; $privEn = $false; $icsErr = ''
    if ($h) {
      $priv = $ics[$h.InterfaceGuid.ToLower()]
      if ($priv) { $privEn = $priv.Enabled }
    }
    if ($uplink) {
      $pub = $ics[$uplink.InterfaceGuid.ToLower()]
      if ($pub) { $pubEn = $pub.Enabled }
    }
    if ($ics.ContainsKey('__error')) { $icsErr = $ics['__error'] }
    $ips = @()
    if ($h) { $ips = (Get-NetIPAddress -InterfaceIndex $h.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).IPAddress }
    Write-Output (Out-Json ([pscustomobject]@{
      Running = $st.Running; Ssid = $st.Ssid; Bssid = $st.Bssid; Channel = $st.Channel
      Clients = $st.Clients; HostedIp = ($ips -join ','); Uplink = ($uplink | Select-Object Name,InterfaceDescription,InterfaceGuid)
      PublicSharing = $pubEn; PrivateSharing = $privEn; IcsError = $icsErr
    }))
  }

  'start' {
    $ssid = $args[1]; $key = $args[2]
    $errs = @()
    if (-not $ssid) { Write-Output (Out-Json ([pscustomobject]@{ Ok = $false; Error = 'SSID empty' })); exit 1 }
    if (-not $key -or $key.Length -lt 8) { Write-Output (Out-Json ([pscustomobject]@{ Ok = $false; Error = 'Key at least 8 chars' })); exit 1 }

    $r1 = (& netsh wlan set hostednetwork mode=allow ssid="$ssid" key="$key" keyusage=persistent 2>&1) -join "`n"
    $r2 = (& netsh wlan start hostednetwork 2>&1) -join "`n"
    if ($LASTEXITCODE -ne 0) { $errs += $r2 }

    # ICS bind: public uplink, private hosted
    $h = Get-HostedAdapter
    $uplink = Get-UplinkAdapter
    $icsErr = ''
    $pubEn = $false; $privEn = $false
    try {
      regsvr32 /s hnetcfg.dll
      $ns = New-Object -ComObject HNetCfg.HNetShare
      Disable-AllIcs $ns
      Start-Sleep -Seconds 1
      $pub = $null; $priv = $null
      foreach ($item in @($ns.EnumEveryConnection)) {
        $pr = $ns.NetConnectionProps.Invoke($item)
        $cfg = $ns.INetSharingConfigurationForINetConnection.Invoke($item)
        $g = $pr.Guid.ToLower()
        if ($uplink -and $g -eq $uplink.InterfaceGuid.ToLower()) { $pub = $cfg }
        if ($h -and $g -eq $h.InterfaceGuid.ToLower()) { $priv = $cfg }
      }
      if ($pub) {
        try { $pub.EnableSharing(0); $pubEn = $true } catch { $errs += ('public ICS: HResult 0x' + $_.Exception.HResult.ToString('X') + ' ' + $_.Exception.Message) }
      } else { $errs += 'uplink adapter not found for ICS' }
      if ($priv) {
        try { $priv.EnableSharing(1); $privEn = $true } catch { $errs += ('private ICS: HResult 0x' + $_.Exception.HResult.ToString('X') + ' ' + $_.Exception.Message) }
      } else { $errs += 'hosted adapter not found for ICS' }
    } catch {
      $errs += ('ICS init: HResult 0x' + $_.Exception.HResult.ToString('X') + ' ' + $_.Exception.Message)
    }

    $st = Read-HostedStatus
    Write-Output (Out-Json ([pscustomobject]@{
      Ok = ($st.Running -and $pubEn); Running = $st.Running; Ssid = $st.Ssid
      PublicSharing = $pubEn; PrivateSharing = $privEn; Errors = $errs
    }))
  }

  'stop' {
    try {
      regsvr32 /s hnetcfg.dll
      $ns = New-Object -ComObject HNetCfg.HNetShare
      Disable-AllIcs $ns
    } catch {}
    $r = (& netsh wlan stop hostednetwork 2>&1) -join "`n"
    Write-Output (Out-Json ([pscustomobject]@{ Ok = $true; Stopped = $true; Msg = $r }))
  }

  'clients' {
    $h = Get-HostedAdapter
    $list = @()
    if ($h) {
      $neighbors = Get-NetNeighbor -InterfaceIndex $h.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue
      foreach ($n in $neighbors) {
        if ($n.LinkLayerAddress -eq '00-00-00-00-00-00') { continue }
        $ip = $n.IPAddress
        if ($ip -match '^(224\.|239\.|255\.|169\.254\.|127\.)') { continue }
        if ($n.LinkLayerAddress -match '^FF-FF-FF') { continue }
        $list += [pscustomobject]@{ Ip = $ip; Mac = ($n.LinkLayerAddress -replace '-',':').ToUpper(); State = $n.State }
      }
    }
    Write-Output (Out-Json ([pscustomobject]@{ Clients = $list }))
  }

  'traffic' {
    $h = Get-HostedAdapter
    $rx = 0; $tx = 0
    if ($h) {
      $stat = Get-NetAdapterStatistics -Name $h.Name -ErrorAction SilentlyContinue
      if ($stat) { $rx = [int64]$stat.ReceivedBytes; $tx = [int64]$stat.SentBytes }
    }
    Write-Output (Out-Json ([pscustomobject]@{ RxBytes = $rx; TxBytes = $tx }))
  }

  'dns' {
    $on = ($args[1] -eq 'on')
    $uplink = Get-UplinkAdapter
    if (-not $uplink) { Write-Output (Out-Json ([pscustomobject]@{ Ok = $false; Error = 'uplink not found' })); exit 1 }
    if ($on) {
      Set-DnsClientServerAddress -InterfaceIndex $uplink.InterfaceIndex -ServerAddresses @('223.5.5.5','119.29.29.29') -ErrorAction SilentlyContinue
    } else {
      Set-DnsClientServerAddress -InterfaceIndex $uplink.InterfaceIndex -ResetServerAddresses -ErrorAction SilentlyContinue
    }
    Write-Output (Out-Json ([pscustomobject]@{ Ok = $true; Dns = $on }))
  }

  'block' {
    $ip = $args[1]
    $name = 'wifi-block-' + ($ip -replace '[^0-9a-zA-Z.]', '')
    if ($ip) {
      Remove-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
      New-NetFirewallRule -DisplayName $name -Direction Inbound -RemoteAddress $ip -Action Block -Profile Any -ErrorAction SilentlyContinue | Out-Null
      Write-Output (Out-Json ([pscustomobject]@{ Ok = $true; Blocked = $ip }))
    } else { Write-Output (Out-Json ([pscustomobject]@{ Ok = $false; Error = 'no ip' })); exit 1 }
  }

  'unblock' {
    $ip = $args[1]
    $name = 'wifi-block-' + ($ip -replace '[^0-9a-zA-Z.]', '')
    Remove-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
    Write-Output (Out-Json ([pscustomobject]@{ Ok = $true; Unblocked = $ip }))
  }

  'restart' {
    & netsh wlan stop hostednetwork 2>&1 | Out-Null
    Start-Sleep -Seconds 1
    $res = & powershell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath start $args[1] $args[2]
    Write-Output ($res -join "`n")
  }

  'disks' {
    $disks = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction SilentlyContinue |
      ForEach-Object { $_.DeviceID + " (" + ($_.FileSystem) + ")" })
    Write-Output (Out-Json ([pscustomobject]@{ Disks = $disks }))
  }

  default {
    Write-Output (Out-Json ([pscustomobject]@{ Ok = $false; Error = 'unknown action: ' + $action }))
    exit 1
  }
}

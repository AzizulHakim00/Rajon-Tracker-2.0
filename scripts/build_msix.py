"""Generate the package manifest for a Windows SDK MakeAppx build."""
import re
from xml.sax.saxutils import escape, quoteattr


def make_manifest(identity_name, publisher, publisher_display_name, display_name, version):
    if (
        not re.fullmatch(r"[A-Za-z0-9.-]{3,50}", identity_name)
        or identity_name in {"CHANGEME", "YourCompany.App"}
        or not publisher.startswith("CN=")
        or len(publisher) <= 3
    ):
        raise ValueError("Provide the assigned package identity and publisher.")
    parts = version.split(".")
    if len(parts) != 4 or any(not part.isascii() or not part.isdigit() or int(part) > 65535 for part in parts):
        raise ValueError("MSIX requires four numeric version components between 0 and 65535.")
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name={quoteattr(identity_name)} Publisher={quoteattr(publisher)}
            Version={quoteattr(version)} ProcessorArchitecture="x64"/>
  <Properties>
    <DisplayName>{escape(display_name)}</DisplayName>
    <PublisherDisplayName>{escape(publisher_display_name)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.22000.0" MaxVersionTested="10.0.26100.0"/>
  </Dependencies>
  <Resources><Resource Language="en-us"/></Resources>
  <Applications>
    <Application Id="RajonTracker" Executable="Rajon_Tracker.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName={quoteattr(display_name)} Description="Rajon Tracker"
          Square150x150Logo="Assets\\Square150x150Logo.png"
          Square44x44Logo="Assets\\Square44x44Logo.png" BackgroundColor="transparent"/>
    </Application>
  </Applications>
  <Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
</Package>
'''

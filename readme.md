# Cast Rasp

Application Python pour diffuser de la musique depuis une carte son USB vers un Google Nest Mini automatiquement.

## Prérequis
- Un Raspberry Pi avec Debian Trixie (ou autre Debian/Raspbian récent)
- Une carte son USB (ex: Behringer UFO202)
- Un Google Nest Mini

## Installation

1. Clonez ce dépôt sur votre Raspberry Pi.
2. Rendez le script d'installation exécutable :
   ```bash
   chmod +x install.sh
   ```
3. Lancez le script d'installation :
   ```bash
   ./install.sh
   ```

## Configuration

### Google Nest Mini
Éditez le fichier `config.json` pour définir le nom de votre appareil Google Home :
```json
{
  "nest_name": "Salon",
  "icecast_port": 8000,
  "mount_point": "stream.ogg",
  "volume": 0.5
}
```

### Carte Son et Audio
Éditez `darkice.cfg` si votre carte son n'est pas sur `hw:1,0` ou si vous souhaitez changer le débit binaire (256kbps par défaut).

## Services
L'application installe deux services systemd qui se lancent au démarrage :
- `darkice.service` : Gère la capture et l'encodage audio.
- `nest-cast.service` : Gère la connexion automatique au Google Nest Mini.

Vous pouvez les gérer avec `systemctl` :
```bash
sudo systemctl status darkice
sudo systemctl status nest-cast
```

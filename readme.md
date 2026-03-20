# Cast Rasp

Application Python pour diffuser de la musique depuis une carte son USB vers un Google Nest Mini automatiquement.

## Prérequis
- Un Raspberry Pi avec Debian Trixie (ou autre Debian/Raspbian récent)
- Une carte son USB (ex: Behringer UFO202)
- Un Google Nest Mini
- Icecast2 configuré et actif

## Installation Rapide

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

### 1. Mot de passe Icecast
Le script d'installation installe `icecast2`. Par défaut, le mot de passe est configuré sur `test123` dans les fichiers `darkice-mp3.cfg` et `darkice-ogg.cfg`.
- Vérifiez ou modifiez le mot de passe dans `/etc/icecast2/icecast.xml` (balise `<source-password>`).
- Assurez-vous d'utiliser le même mot de passe dans vos fichiers `.cfg` (`password = ...`). **Attention : évitez les espaces dans le mot de passe.**

### 2. Choix du Codec (MP3 ou OGG)
Vous pouvez basculer entre le format MP3 et OGG en modifiant le fichier `config.json` :
```json
{
  "nest_name": "Salon",
  "icecast_port": 8000,
  "mount_point": "stream.mp3",
  "volume": 0.5,
  "codec": "MP3"
}
```
Pour passer en OGG, changez `"codec": "MP3"` par `"codec": "OGG"`.

Après avoir modifié `config.json`, appliquez les changements avec :
```bash
./restart_stream.sh
```
Ce script mettra à jour le point de montage et relancera les services automatiquement.

### 3. Carte Son
Les fichiers de configuration utilisent par défaut `plughw:1,0`. Si votre carte son est sur un autre port, modifiez le paramètre `device` dans `darkice-mp3.cfg` et `darkice-ogg.cfg`.

## Utilisation et Maintenance

L'application installe deux services systemd qui se lancent au démarrage :
- `darkice.service` : Capture l'audio USB et l'envoie vers Icecast en MP3 256kbps.
- `nest-cast.service` : Connecte automatiquement le Google Nest Mini au flux.

Commandes utiles :
```bash
# Vérifier le statut
sudo systemctl status darkice
sudo systemctl status nest-cast

# Redémarrer
sudo systemctl restart darkice
sudo systemctl restart nest-cast

# Voir les logs du cast
sudo journalctl -u nest-cast -f
```

## Troubleshooting
Si le son ne sort pas :
1. Testez si Darkice se connecte bien à Icecast : `sudo darkice -c darkice.cfg`.
2. Vérifiez que vous pouvez entendre le flux sur un ordinateur avec VLC : `http://<IP_DU_PI>:8000/stream.mp3`.
3. Vérifiez les logs systemd avec `journalctl`.

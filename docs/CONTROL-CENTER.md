# Zenova Control Center

The first Zenova-owned graphical utility is a GTK4 application that provides:
- system and desktop overview
- memory, kernel and architecture information
- quick launchers for common desktop tools
- read-only AppArmor and firewall service status
- basic appearance and release information

The application intentionally does not perform privileged system changes. Settings that require elevated permissions must later be implemented through narrowly scoped polkit actions and reviewed helper services, not by running the GUI as root.

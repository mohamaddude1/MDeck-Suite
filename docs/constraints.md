# Constraint log — MDeck Suite

## 2026-12-14 — No Enavevo SSH shortcut (Sq00ky issue #86)

Sq00ky's overnight comment on issue #86 confirms: **no Enavevo
exploit exists for opening SSH without the L4 key.**

Rules from this, binding on installer and native routes:

- Do not build any installer or native route around an Enavevo
  SSH shortcut. That route does not exist; do not design,
  promise, or leave placeholder code/docs implying it might.
- Keep the proven entry routes only: NBTApps / NBT-AAD's
  established install path (detection-only for MDeck, never
  touched), and the existing CalgonDD / iDriveDeck / OwlDrive
  installer patterns.
- **SSH-already-unlocked is an explicit assumption** wherever
  MDeck install steps use SSH/ENET shell access: the head unit
  must already have SSH open via a legitimate unlock (L4 key
  route / user's existing unlock tooling) before MDeck's
  installer runs. State this assumption in install docs and
  installer UI copy; never imply MDeck opens SSH itself.
- If SSH is not already unlocked, the correct behaviour is a
  clear refusal with the assumption named, not a workaround.

Source: Sq00ky issue #86 comment, relayed 2026-12-14.

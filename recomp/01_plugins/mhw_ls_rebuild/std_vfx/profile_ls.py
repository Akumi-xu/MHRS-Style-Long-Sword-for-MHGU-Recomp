"""Shared build profiles for the ordinary plugin and its private ARC."""
from pathlib import Path
import stat

FEATURES = ('--release11', '--detail', '--gu-line', '--spirit-body',
            '--shared-spirit', '--veil', '--aura', '--azure', '--prism')
RELEASE = '1.40.0'
THREAD_FRAMES = 20

def profile(args):
    if args == ['--release12']:
        return FEATURES, RELEASE
    # Preserve the historical cumulative preview builds, independent of flag order.
    enabled = FEATURES[:len(args)]
    if len(args) != len(enabled) or set(args) != set(enabled):
        raise ValueError('Use --release12 or a complete set of preview features')
    return enabled, f'1.1.{len(enabled)-1}' if enabled else None

def pose_count(features):
    for flag, count in (('--veil',216),('--gu-line',208),('--detail',200)):
        if flag in features:
            return count
    return 184


def checked_stage(root):
    """Reject redirected output before copying sources or updating staged files."""
    stage = root / "02_build/latest/ls-vfx12"

    def check(path):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked build path: {path}")
        return info

    for parent in (root, stage.parent.parent, stage.parent, stage):
        try:
            info = check(parent)
        except FileNotFoundError:
            return stage
        if not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError(parent)

    pending = [stage]
    while pending:
        for path in pending.pop().iterdir():
            info = check(path)
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            # Cargo links its own target/deps outputs. Source copies, payload and
            # generated assets must never share a writable file with another tree.
            elif info.st_nlink > 1 and path.relative_to(stage).parts[0] != "target":
                raise ValueError(f"Hard-linked build file: {path}")
    return stage

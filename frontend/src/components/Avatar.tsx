import { avatarColor, initials } from '../utils/format'

export function Avatar({ name, size = 'md' }: { name: string; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <span
      className={'avatar avatar-' + size}
      style={{ backgroundColor: avatarColor(name) }}
      title={name}
      aria-hidden="true"
    >
      {initials(name)}
    </span>
  )
}

export interface Module {
  id: string
  name: string
  description: string
  icon: string
  color: string
  path: string
  enabled: boolean
}

export interface ActivityItem {
  id: string
  title: string
  description: string
  icon: string
  color: string
  time: string
  badge?: {
    text: string
    color: string
  }
}

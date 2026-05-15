const SPECIES_COLORS: Record<string, string> = {
  '鲫': '#ff4444',
  '鲤': '#44ff44',
  '鲇': '#4488ff',
  '泥鳅': '#ffaa00',
  '高原鳅': '#ff44ff',
  '麦穗鱼': '#44ffff',
  '中华青鳉': '#ff8844',
  '小黄黝鱼': '#8844ff',
  '拉萨裸裂尻鱼': '#44ff88',
  '波氏吻虾虎鱼': '#ff4488',
}

export function speciesColor(name: string): string {
  return SPECIES_COLORS[name] || '#888'
}

export const ALL_SPECIES = Object.keys(SPECIES_COLORS)

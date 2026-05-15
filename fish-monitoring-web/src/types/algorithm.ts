// Algorithm Meta types — 鱼类智能识别算法仓库

export type AlgorithmFramework = 'ONNX' | 'TensorRT' | 'PyTorch' | 'OpenVINO' | 'RKNN'
export type ModelFormat = '.pt' | '.onnx' | '.engine' | '.rknn' | '.bin' | '.weights'
export type AlgorithmStatus = 'active' | 'inactive' | 'importing' | 'error'
export type ImportStep = 1 | 2 | 3 | 4

export interface AlgorithmMeta {
  id: string
  name: string
  displayName: string
  category: string
  description: string
  version: string
  framework: AlgorithmFramework
  modelFormat: ModelFormat
  outputType: 'detection' | 'classification' | 'segmentation' | 'counting'
  defaultFrequency: number
  defaultParams: Record<string, any>
  labels: string[]
  packagePath: string
  packageSize: number
  supportedCodec: string[]
  status: AlgorithmStatus
  bindCount: number
  createdAt: string
  updatedAt: string
}

export interface AlgorithmValidationResult {
  valid: boolean
  errors: ValidationItem[]
  warnings: ValidationItem[]
  files: PackageFile[]
}

export interface ValidationItem {
  path: string
  message: string
  severity: 'error' | 'warning'
}

export interface PackageFile {
  name: string
  size: number
  type: 'model' | 'config' | 'labels' | 'readme' | 'other'
  status: 'ok' | 'missing' | 'invalid'
}

export interface AlgorithmImportForm {
  importMode: 'local' | 'server' | 'container'
  name: string
  displayName: string
  category: string
  description: string
  version: string
  framework: AlgorithmFramework
  modelFormat: ModelFormat
  file?: File
  serverPath: string
  imageUrl: string
  validationResult?: AlgorithmValidationResult
}

// --- 标签映射 ---

export const FRAMEWORK_LABELS: Record<AlgorithmFramework, string> = {
  ONNX: 'ONNX',
  TensorRT: 'TensorRT',
  PyTorch: 'PyTorch',
  OpenVINO: 'OpenVINO',
  RKNN: 'RKNN',
}

export const MODEL_FORMAT_LABELS: Record<ModelFormat, string> = {
  '.pt': 'PyTorch (.pt)',
  '.onnx': 'ONNX (.onnx)',
  '.engine': 'TensorRT (.engine)',
  '.rknn': 'Rockchip (.rknn)',
  '.bin': 'Binary (.bin)',
  '.weights': 'Darknet (.weights)',
}

export const ALGORITHM_STATUS_LABELS: Record<AlgorithmStatus, string> = {
  active: '已激活',
  inactive: '未激活',
  importing: '导入中',
  error: '异常',
}

// 鱼类智能识别领域算法分类
export const ALGORITHM_CATEGORIES = [
  '鱼类目标检测',
  '鱼类物种分类',
  '鱼类个体分割',
  '小鱼计数',
  '鱼类行为分析',
  '移动侦测',
  '摄像头异常检测',
]

export function createDefaultImportForm(): AlgorithmImportForm {
  return {
    importMode: 'local',
    name: '',
    displayName: '',
    category: '鱼类目标检测',
    description: '',
    version: '1.0.0',
    framework: 'ONNX',
    modelFormat: '.onnx',
    serverPath: '',
    imageUrl: '',
  }
}

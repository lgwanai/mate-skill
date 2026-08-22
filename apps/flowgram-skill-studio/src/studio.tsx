import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { MutableRefObject } from 'react';
import {
  delay,
  EditorRenderer,
  Field,
  FlowNodeMeta,
  FreeLayoutEditorProvider,
  FreeLayoutPluginContext,
  FreeLayoutProps,
  WorkflowDocument,
  WorkflowJSON,
  WorkflowNodeEntity,
  WorkflowNodeProps,
  WorkflowNodeRegistry,
  WorkflowNodeRenderer,
  useClientContext,
  useNodeRender,
  useService,
} from '@flowgram.ai/free-layout-editor';
import { createFreeSnapPlugin } from '@flowgram.ai/free-snap-plugin';

import { loadStatus, loadWorkflow, publishWorkflow, saveWorkflow } from './api';
import type { ConditionBranch, NodeData, StudioPayload, StudioStatus } from './types';

const CATEGORY_LABELS: Record<NodeData['category'], string> = {
  start: '开始',
  stage: '执行',
  condition: '判断',
  tool: '工具',
  gate: '检查',
};

const DEFAULT_NODE_TITLES: Record<NodeData['category'], string> = {
  start: '开始',
  stage: '新步骤',
  condition: '判断情况',
  tool: '使用工具',
  gate: '检查结果',
};

const STATUS_LABELS: Record<StudioStatus['state'], string> = {
  draft: '未发布',
  published: '已发布',
  building: '正在打包',
  waiting_user: '等待补充',
  packaged: '已打包',
  failed: '处理失败',
};

const ADDABLE_TYPES = [
  { type: 'stage', label: '执行一步', hint: '整理、生成或处理内容' },
  { type: 'condition', label: '判断分支', hint: '根据情况走不同路线' },
  { type: 'tool', label: '使用工具', hint: '操作文件、网页或消息' },
  { type: 'gate', label: '检查结果', hint: '确认结果符合要求' },
] as const;

const INPUT_SOURCE_OPTIONS = [
  { value: 'previous', label: '使用上一步的结果', technical: '上游节点输出' },
  { value: 'user', label: '由用户提供', technical: '用户在运行时提供的内容' },
  { value: 'file', label: '来自文件或表格', technical: '用户选择的文件或表格' },
  { value: 'system', label: '来自已有系统', technical: '已授权业务系统中的数据' },
  { value: 'none', label: '这一步不需要输入', technical: '无需额外输入' },
] as const;

const ACTION_OPTIONS = [
  { value: 'summarize', label: '总结内容', technical: '提炼输入中的重点并生成清晰摘要' },
  { value: 'extract', label: '提取关键信息', technical: '从输入中识别并提取任务所需的关键信息' },
  { value: 'create', label: '生成新内容', technical: '根据输入和业务要求生成新的内容' },
  { value: 'transform', label: '整理或转换格式', technical: '整理输入并转换为目标格式' },
  { value: 'notify', label: '发送通知', technical: '将处理结果发送给指定接收方' },
  { value: 'save', label: '保存结果', technical: '将处理结果保存到约定位置' },
  { value: 'custom', label: '其他任务', technical: '按照补充说明完成本步骤' },
] as const;

const OUTPUT_OPTIONS = [
  { value: 'text', label: '一段文字', technical: '清晰、可直接阅读的文字结果' },
  { value: 'structured', label: '一份结构化清单', technical: '字段完整的结构化结果' },
  { value: 'file', label: '一个文件', technical: '可下载或供下游使用的结果文件' },
  { value: 'decision', label: '一个判断结果', technical: '明确的分支选择与判断依据' },
  { value: 'message', label: '一条通知消息', technical: '已发送的消息及发送回执' },
] as const;

const REVIEW_OPTIONS = [
  { value: 'auto', label: '自动检查结果是否完整', technical: '自动检查输出存在、内容完整且可供下一步使用' },
  { value: 'confirm', label: '完成后让用户确认', technical: '展示结果并等待用户确认后再继续' },
  { value: 'completeness', label: '检查必填内容', technical: '检查所有必填内容均已填写且格式正确' },
  { value: 'custom', label: '按我的要求检查', technical: '按照补充的检查要求验收结果' },
] as const;

const ERROR_OPTIONS = [
  { value: 'retry_then_ask', label: '自动重试，再询问用户', technical: '失败后自动重试一次；仍失败则说明原因并向用户询问' },
  { value: 'ask', label: '直接询问用户', technical: '停止当前步骤，说明缺少的信息并向用户询问' },
  { value: 'skip', label: '跳过这一步并继续', technical: '记录跳过原因，保留已有结果并继续后续步骤' },
  { value: 'stop', label: '停止整个流程', technical: '记录失败原因并停止流程，等待用户处理' },
] as const;

const TOOL_OPTIONS = [
  { value: 'browser', label: '浏览网页', technical: '使用浏览器访问页面并完成指定操作' },
  { value: 'file', label: '读写文件', technical: '读取或写入项目范围内的文件' },
  { value: 'message', label: '发送消息', technical: '使用已连接的消息服务发送内容' },
  { value: 'sheet', label: '处理表格', technical: '读取、整理或更新表格数据' },
  { value: 'existing-skill', label: '使用已有 Skill', technical: '调用与任务匹配且已登记的 Skill' },
  { value: 'other', label: '其他工具', technical: '使用补充说明中指定的工具完成任务' },
] as const;

const optionTechnical = <T extends readonly { value: string; technical: string }[]>(options: T, value: string) =>
  options.find((item) => item.value === value)?.technical || '';

const defaultNodeData = (category: NodeData['category'], index = 1): NodeData => ({
  title: category === 'start' ? '开始' : `${DEFAULT_NODE_TITLES[category]} ${index}`,
  slug: category === 'start' ? 'start' : `${category}-${index}`,
  category,
  description: category === 'start' ? '' : '完成本步骤后，把结果交给下一步使用。',
  enabled: true,
  inputSource: 'previous',
  actionType: category === 'condition' ? 'extract' : category === 'tool' ? 'custom' : 'create',
  outputType: category === 'condition' ? 'decision' : 'structured',
  reviewMode: category === 'gate' ? 'confirm' : 'auto',
  errorStrategy: 'retry_then_ask',
  toolType: 'browser',
  inputs: '上游节点输出',
  process: category === 'condition'
    ? '根据配置的业务条件判断应该进入哪个分支'
    : category === 'tool'
      ? ''
      : category === 'gate'
        ? '检查上一步结果是否符合业务要求'
        : '根据输入和业务要求生成新的内容',
  outputs: category === 'condition' ? '明确的分支选择与判断依据' : '字段完整的结构化结果',
  gate: category === 'gate' ? '展示检查结果并等待用户确认后再继续' : '自动检查输出存在、内容完整且可供下一步使用',
  exception: '失败后自动重试一次；仍失败则说明原因并向用户询问',
  successCriteria: '必需输出存在、格式正确且通过质量门禁',
  failureCriteria: '输入缺失、执行错误或输出未达到验收标准',
  timeoutSeconds: 300,
  maxRetries: 1,
  requiredArtifacts: '.mate/artifacts/{node-id}.md | Markdown | 内容非空且引用可解析',
  externalSkills: '',
  instructionTarget: 'Agent',
  allowedActions: '读取已声明输入；执行节点处理；写入约定产物',
  prohibitedActions: '跳过门禁；调用未登记工具；覆盖无关文件',
  completionReceipt: 'node_id, status, output_path, quality_result, next_action',
  testScenario: '验证当前步骤在安全示例输入下可以正常完成',
  testInput: '由 Agent 根据本步骤要求生成安全的最小示例',
  testExecution: '由 Agent 按步骤描述实际执行一次并保存执行证据',
  testExpected: '产生所选结果并通过本步骤的检查要求',
  testCleanup: '删除测试临时文件；无临时数据则记录 not_required',
  ...(category === 'condition'
    ? {
        branches: [
          {
            id: `if_${Math.random().toString(36).slice(2, 8)}`,
            label: '符合要求',
            operator: 'ai' as const,
            value: '',
            expression: '由 Agent 根据“符合要求”的业务含义判断',
          },
          { id: 'else', label: '否则', expression: '默认分支', isElse: true },
        ],
      }
    : {}),
  ...(category === 'start'
    ? {
        skillId: 'my-digital-employee',
        skillName: '我的数字员工',
        commandPrefix: 'my-skill',
        version: '0.1.0',
        description: '通过可视化工作流执行结构化业务流程。',
        globalRules: '中文优先\n先校验输入再执行\n所有状态变化必须落盘',
      }
    : {}),
});

const makeId = (type: string) =>
  `${type}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;

function InlineAddMenu({
  source,
  sourcePortId,
  branchIndex = 0,
  onSelect,
}: {
  source: WorkflowNodeEntity;
  sourcePortId?: string;
  branchIndex?: number;
  onSelect: (node: WorkflowNodeEntity) => void;
}) {
  const [open, setOpen] = useState(false);
  const document = useService(WorkflowDocument);
  const context = useClientContext();

  const addAfter = useCallback(async (type: string) => {
    const registry = document.getNodeRegistry(type);
    const fallbackId = makeId(type);
    const base = registry.onAdd?.(context) || {
      id: fallbackId,
      type,
      data: { ...defaultNodeData(type as NodeData['category']), slug: fallbackId.replace(/_/g, '-') },
    };
    const sourceJSON = document.toJSON().nodes.find((item) => item.id === source.id);
    const sourcePosition = sourceJSON?.meta?.position || { x: 0, y: 0 };
    const position = {
      x: sourcePosition.x + 360,
      y: sourcePosition.y + branchIndex * 190,
    };
    const node = document.createWorkflowNodeByType(type, position, base);
    await delay(30);
    document.linesManager.createLine({
      from: source.id,
      to: node.id,
      ...(sourcePortId ? { fromPort: sourcePortId } : {}),
    });
    setOpen(false);
    onSelect(node);
  }, [branchIndex, context, document, onSelect, source, sourcePortId]);

  return (
    <span className={`inline-add ${open ? 'open' : ''}`} onClick={(event) => event.stopPropagation()}>
      <button type="button" className="inline-add-trigger" aria-label="创建下一步" onClick={() => setOpen((value) => !value)}>
        <svg aria-hidden="true" viewBox="0 0 20 20"><path d="M10 4v12M4 10h12" /></svg>
        <span>下一步</span>
      </button>
      {open && (
        <span className="inline-add-menu">
          {ADDABLE_TYPES.map((item) => (
            <button key={item.type} type="button" onClick={() => addAfter(item.type)}>
              <strong>{item.label}</strong><small>{item.hint}</small>
            </button>
          ))}
        </span>
      )}
    </span>
  );
}

function NodeCard({ onSelect }: { onSelect: (node: WorkflowNodeEntity) => void }) {
  const { node, form } = useNodeRender();
  const values = (form?.values || {}) as Partial<NodeData>;
  const category = values.category || (node.flowNodeType as NodeData['category']);
  const meta = node.getNodeMeta<FlowNodeMeta>();
  const branches = values.branches || [];

  useEffect(() => {
    if (category !== 'condition') return;
    const frame = window.requestAnimationFrame(() => node.ports.updateDynamicPorts());
    return () => window.cancelAnimationFrame(frame);
  }, [branches, category, node]);

  return (
    <WorkflowNodeRenderer className={`mate-node mate-node-${category}`} node={node} style={meta.wrapperStyle}>
      <div className="mate-node-body" role="button" tabIndex={0} onClick={() => onSelect(node)} onKeyDown={(event) => event.key === 'Enter' && onSelect(node)}>
        <span className="mate-node-kind">{CATEGORY_LABELS[category] || category}</span>
        <strong>{values.title || '未命名节点'}</strong>
        <small>{values.description || (category === 'start' ? '配置 Skill 基本信息' : '点击配置节点属性')}</small>
        {category !== 'start' && (
          <span className={`mate-node-state ${values.enabled === false ? 'disabled' : ''}`}>
            {values.enabled === false ? '已停用' : '已启用'}
          </span>
        )}
        {category === 'condition' ? (
          <span className="condition-branch-list">
            {branches.map((branch, index) => (
              <span className="condition-branch" key={branch.id}>
                <span className="condition-branch-copy"><b>{branch.label}</b><em>{branch.expression || '待设置条件'}</em></span>
                <span className="condition-branch-port" data-port-id={branch.id} data-port-type="output" />
                <InlineAddMenu source={node} sourcePortId={branch.id} branchIndex={index} onSelect={onSelect} />
              </span>
            ))}
          </span>
        ) : (
          <InlineAddMenu source={node} onSelect={onSelect} />
        )}
      </div>
    </WorkflowNodeRenderer>
  );
}

function createRegistries(): WorkflowNodeRegistry[] {
  return (['start', 'stage', 'condition', 'tool', 'gate'] as const).map((type) => ({
    type,
    meta: {
      isStart: type === 'start',
      deleteDisable: type === 'start',
      copyDisable: type === 'start',
      defaultPorts:
        type === 'start'
          ? [{ type: 'output' }]
          : type === 'condition'
            ? [{ type: 'input' }]
            : [{ type: 'input' }, { type: 'output' }],
      useDynamicPort: type === 'condition',
      size: type === 'condition' ? { width: 300, height: 250 } : { width: 270, height: 148 },
    },
    onAdd: () => {
      const id = makeId(type);
      return {
        id,
        type,
        data: { ...defaultNodeData(type), slug: type === 'start' ? 'start' : id.replace(/_/g, '-') },
      };
    },
  }));
}

function useEditorProps(
  initialData: WorkflowJSON,
  onSelect: (node: WorkflowNodeEntity) => void,
  onDirty: () => void,
  contextRef: MutableRefObject<FreeLayoutPluginContext | null>
): FreeLayoutProps {
  const registries = useMemo(() => createRegistries(), []);

  return useMemo(
    () => ({
      background: true,
      readonly: false,
      initialData,
      nodeRegistries: registries,
      fromNodeJSON: (_node, json) => json,
      toNodeJSON: (_node, json) => json,
      getNodeDefaultRegistry: (type) => ({
        type,
        meta: { defaultExpanded: true },
        formMeta: {
          render: () => (
            <>
              <Field<string> name="title">{() => <span hidden />}</Field>
            </>
          ),
        },
      }),
      materials: {
        renderDefaultNode: (props: WorkflowNodeProps) => <NodeCard {...props} onSelect={onSelect} />,
      },
      nodeEngine: { enable: true },
      history: { enable: true, enableChangeNode: true },
      canAddLine: (_ctx, fromPort, toPort) => {
        if (fromPort.node === toPort.node) return false;
        return !fromPort.node.lines.allInputNodes.includes(toPort.node);
      },
      canDeleteNode: (_ctx, node) => node.flowNodeType !== 'start',
      onContentChange: () => onDirty(),
      onInit: (ctx) => {
        contextRef.current = ctx;
      },
      onAllLayersRendered: (ctx) => ctx.document.fitView(false),
      onDispose: () => {
        contextRef.current = null;
      },
      plugins: () => [
        createFreeSnapPlugin({
          edgeColor: '#6758d8',
          alignColor: '#6758d8',
          edgeLineWidth: 1,
          alignLineWidth: 1,
          alignCrossWidth: 8,
        }),
      ],
    }),
    [contextRef, initialData, onDirty, onSelect, registries]
  );
}

function TextField({
  label,
  value,
  onChange,
  required,
  multiline,
  hint,
  placeholder,
  example,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  required?: boolean;
  multiline?: boolean;
  hint?: string;
  placeholder?: string;
  example?: string;
}) {
  return (
    <label className="property-field">
      <span>{label}{required && <b> *</b>}</span>
      {multiline ? (
        <textarea rows={4} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <input value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
      )}
      {hint && <small>{hint}</small>}
      {example && <small className="field-example"><b>参考模板</b>{example}</small>}
    </label>
  );
}

function SelectField({
  label,
  value,
  options,
  onChange,
  hint,
}: {
  label: string;
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
  hint?: string;
}) {
  return (
    <label className="property-field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
      {hint && <small>{hint}</small>}
    </label>
  );
}

const branchOperator = (branch: ConditionBranch): NonNullable<ConditionBranch['operator']> => {
  if (branch.operator) return branch.operator;
  return branch.expression ? 'custom' : 'ai';
};

const branchExpression = (operator: NonNullable<ConditionBranch['operator']>, value: string, label: string) => {
  const target = value.trim() || '待填写内容';
  if (operator === 'contains') return `输入包含“${target}”`;
  if (operator === 'equals') return `输入等于“${target}”`;
  if (operator === 'greater') return `输入数值大于 ${target}`;
  if (operator === 'less') return `输入数值小于 ${target}`;
  if (operator === 'empty') return '输入为空';
  if (operator === 'not_empty') return '输入不为空';
  if (operator === 'custom') return value.trim();
  return `由 Agent 根据“${label.trim() || '当前分支'}”的业务含义判断`;
};

const BRANCH_OPERATOR_OPTIONS = [
  { value: 'ai', label: '由 AI 根据分支名称判断' },
  { value: 'contains', label: '内容中包含' },
  { value: 'equals', label: '内容等于' },
  { value: 'greater', label: '数字大于' },
  { value: 'less', label: '数字小于' },
  { value: 'empty', label: '内容为空' },
  { value: 'not_empty', label: '内容不为空' },
  { value: 'custom', label: '自己描述条件' },
] as const;

function ConditionBranchesEditor({
  node,
  branches,
  onChange,
}: {
  node: WorkflowNodeEntity;
  branches: ConditionBranch[];
  onChange: (branches: ConditionBranch[]) => void;
}) {
  const updateBranches = (next: ConditionBranch[]) => {
    onChange(next);
    window.requestAnimationFrame(() => node.ports.updateDynamicPorts());
  };
  const updateBranch = (index: number, patch: Partial<ConditionBranch>) => {
    updateBranches(branches.map((branch, branchIndex) => branchIndex === index ? { ...branch, ...patch } : branch));
  };
  const addBranch = () => {
    const next = [...branches];
    const elseIndex = next.findIndex((branch) => branch.isElse || branch.id === 'else');
    const branch: ConditionBranch = {
      id: `if_${Math.random().toString(36).slice(2, 8)}`,
      label: `条件 ${next.filter((item) => !item.isElse && item.id !== 'else').length + 1}`,
      operator: 'ai',
      value: '',
      expression: `由 Agent 根据“条件 ${next.filter((item) => !item.isElse && item.id !== 'else').length + 1}”的业务含义判断`,
    };
    if (elseIndex >= 0) next.splice(elseIndex, 0, branch);
    else next.push(branch);
    updateBranches(next);
  };
  const removeBranch = (index: number) => updateBranches(branches.filter((_, branchIndex) => branchIndex !== index));

  return (
    <section className="branch-editor">
      <div className="branch-editor-heading"><span>条件分支</span><button type="button" onClick={addBranch}>+ 添加分支</button></div>
      {branches.map((branch, index) => (
        <div className="branch-editor-row" key={branch.id}>
          <div className="branch-editor-main">
            <input
              aria-label={`分支 ${index + 1} 名称`}
              value={branch.label}
              placeholder="例如：需要主管审批"
              onChange={(event) => {
                const label = event.target.value;
                const operator = branchOperator(branch);
                const currentValue = branch.value ?? (operator === 'custom' ? branch.expression : '');
                updateBranch(index, { label, value: currentValue, expression: branchExpression(operator, currentValue, label) });
              }}
            />
            {branch.isElse || branch.id === 'else' ? (
              <span className="branch-default">上面的条件都不符合时，走这里</span>
            ) : (
              <select
                aria-label={`分支 ${index + 1} 判断方式`}
                value={branchOperator(branch)}
                onChange={(event) => {
                  const operator = event.target.value as NonNullable<ConditionBranch['operator']>;
                  updateBranch(index, { operator, value: '', expression: branchExpression(operator, '', branch.label) });
                }}
              >
                {BRANCH_OPERATOR_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
            )}
          </div>
          {!branch.isElse && branch.id !== 'else' && ['contains', 'equals', 'greater', 'less', 'custom'].includes(branchOperator(branch)) && (
            <input
              className="branch-value"
              aria-label={`分支 ${index + 1} 判断内容`}
              value={branch.value ?? (branchOperator(branch) === 'custom' ? branch.expression : '')}
              placeholder={branchOperator(branch) === 'custom' ? '例如：客户明确要求人工复核' : '填写要比较的内容'}
              onChange={(event) => {
                const value = event.target.value;
                updateBranch(index, { value, expression: branchExpression(branchOperator(branch), value, branch.label) });
              }}
            />
          )}
          {!branch.isElse && branch.id !== 'else' && branches.filter((item) => !item.isElse && item.id !== 'else').length > 1 && (
            <button type="button" className="branch-remove" aria-label={`删除分支 ${index + 1}`} onClick={() => removeBranch(index)}>×</button>
          )}
        </div>
      ))}
      <small>给分支起一个业务名称，再选择判断方式。每个分支都可以继续添加下一步。</small>
    </section>
  );
}

function PropertyPanel({
  node,
  revision,
  onDelete,
}: {
  node: WorkflowNodeEntity | null;
  revision: number;
  onDelete: () => void;
}) {
  const [, forceRender] = useState(0);
  useEffect(() => forceRender((value) => value + 1), [node, revision]);

  if (!node?.form) {
    return (
      <aside className="property-panel empty">
        <div>
          <span className="eyebrow">节点属性</span>
          <h2>选择一个节点</h2>
          <p>点击画布中的节点，用几个简单选项说明这一步要做什么。</p>
        </div>
      </aside>
    );
  }

  const values = node.form.values as NodeData;
  const isStart = node.flowNodeType === 'start';
  const update = (key: keyof NodeData, value: NodeData[keyof NodeData]) => {
    node.form!.setValueIn(key, value);
    forceRender((current) => current + 1);
  };
  const updateMany = (patch: Partial<NodeData>) => {
    Object.entries(patch).forEach(([key, value]) => node.form!.setValueIn(key, value));
    forceRender((current) => current + 1);
  };

  const updateInputSource = (value: string) => updateMany({
    inputSource: value as NodeData['inputSource'],
    inputs: optionTechnical(INPUT_SOURCE_OPTIONS, value),
  });
  const updateAction = (value: string) => {
    const process = value === 'custom' ? '' : optionTechnical(ACTION_OPTIONS, value);
    updateMany({
      actionType: value as NodeData['actionType'],
      process,
      description: process || '',
    });
  };
  const updateOutput = (value: string) => updateMany({
    outputType: value as NodeData['outputType'],
    outputs: optionTechnical(OUTPUT_OPTIONS, value),
  });
  const updateReview = (value: string) => updateMany({
    reviewMode: value as NodeData['reviewMode'],
    gate: value === 'custom' ? '' : optionTechnical(REVIEW_OPTIONS, value),
  });
  const updateError = (value: string) => updateMany({
    errorStrategy: value as NodeData['errorStrategy'],
    exception: optionTechnical(ERROR_OPTIONS, value),
    maxRetries: value === 'retry_then_ask' ? 1 : 0,
  });

  return (
    <aside className="property-panel">
      <div className="property-heading">
        <div>
          <span className="eyebrow">{isStart ? '基本信息' : '设置这一步'}</span>
          <h2>{values.title || '未命名节点'}</h2>
          {!isStart && <span className={`property-kind kind-${values.category}`}>{CATEGORY_LABELS[values.category]}</span>}
        </div>
        {!isStart && (
          <label className="switch-row">
            <input
              type="checkbox"
              checked={values.enabled !== false}
              onChange={(event) => update('enabled', event.target.checked)}
            />
            启用
          </label>
        )}
      </div>

      {isStart ? (
        <>
          <TextField
            label="这个数字员工叫什么？"
            required
            value={values.skillName || ''}
            placeholder="例如：门店日报助手"
            onChange={(value) => update('skillName', value)}
          />
          <TextField
            label="它主要帮你做什么？"
            required
            multiline
            value={values.description || ''}
            placeholder="用一句话说明使用场景和最终结果"
            example="每天读取门店销售表，找出异常数据，并生成一份可发送给店长的日报。"
            onChange={(value) => update('description', value)}
          />
          <div className="auto-note"><b>其余设置已自动完成</b><span>发布信息、执行规则和测试要求会按 Skill 规范生成。</span></div>
        </>
      ) : (
        <>
          <TextField
            label="这一步叫什么？"
            required
            value={values.title || ''}
            placeholder="例如：整理客户需求"
            onChange={(value) => update('title', value)}
          />

          {values.category === 'stage' && (
            <>
              <SelectField label="内容从哪里来？" value={values.inputSource || 'previous'} options={INPUT_SOURCE_OPTIONS} onChange={updateInputSource} />
              <SelectField label="这一步要做什么？" value={values.actionType || 'create'} options={ACTION_OPTIONS} onChange={updateAction} />
              {values.actionType === 'custom' && (
                <TextField
                  label="具体要怎么做？"
                  required
                  multiline
                  value={values.process || ''}
                  placeholder="写清楚动作和需要保留的内容"
                  example="把客户留言按产品、预算、时间三类整理；原话不要改写。"
                  onChange={(value) => updateMany({ process: value, description: value })}
                />
              )}
              <SelectField label="完成后得到什么？" value={values.outputType || 'structured'} options={OUTPUT_OPTIONS} onChange={updateOutput} />
              <SelectField label="怎样确认完成了？" value={values.reviewMode || 'auto'} options={REVIEW_OPTIONS} onChange={updateReview} />
              {values.reviewMode === 'custom' && (
                <TextField
                  label="你的检查要求"
                  required
                  multiline
                  value={values.gate || ''}
                  placeholder="说明哪些内容必须出现"
                  example="结果必须包含客户姓名、联系方式和明确的下一步行动。"
                  onChange={(value) => update('gate', value)}
                />
              )}
              <SelectField label="做不下去时怎么办？" value={values.errorStrategy || 'retry_then_ask'} options={ERROR_OPTIONS} onChange={updateError} />
            </>
          )}

          {values.category === 'condition' && (
            <>
              <SelectField label="根据什么内容判断？" value={values.inputSource || 'previous'} options={INPUT_SOURCE_OPTIONS} onChange={updateInputSource} />
              <ConditionBranchesEditor
                node={node}
                branches={values.branches || []}
                onChange={(branches) => update('branches', branches)}
              />
              <SelectField label="无法判断时怎么办？" value={values.errorStrategy || 'ask'} options={ERROR_OPTIONS} onChange={updateError} />
            </>
          )}

          {values.category === 'tool' && (
            <>
              <SelectField
                label="要使用哪类能力？"
                value={values.toolType || 'browser'}
                options={TOOL_OPTIONS}
                onChange={(value) => updateMany({ toolType: value as NodeData['toolType'], description: optionTechnical(TOOL_OPTIONS, value) })}
              />
              <TextField
                label="具体要完成什么？"
                required
                multiline
                value={values.process || ''}
                placeholder="描述对象、动作和期望结果"
                example="打开订单后台，下载当天已付款订单，并保存为 Excel 文件。"
                onChange={(value) => updateMany({ process: value, description: value })}
              />
              <SelectField label="需要什么内容？" value={values.inputSource || 'previous'} options={INPUT_SOURCE_OPTIONS} onChange={updateInputSource} />
              <SelectField label="完成后得到什么？" value={values.outputType || 'file'} options={OUTPUT_OPTIONS} onChange={updateOutput} />
              <SelectField label="工具失败时怎么办？" value={values.errorStrategy || 'retry_then_ask'} options={ERROR_OPTIONS} onChange={updateError} />
            </>
          )}

          {values.category === 'gate' && (
            <>
              <SelectField label="怎样检查上一步的结果？" value={values.reviewMode || 'confirm'} options={REVIEW_OPTIONS} onChange={updateReview} />
              {values.reviewMode === 'custom' && (
                <TextField
                  label="你的检查要求"
                  required
                  multiline
                  value={values.gate || ''}
                  placeholder="写出必须满足的条件"
                  example="总金额必须与订单明细相加一致，并且每条异常都有处理建议。"
                  onChange={(value) => update('gate', value)}
                />
              )}
              <SelectField label="检查未通过时怎么办？" value={values.errorStrategy || 'ask'} options={ERROR_OPTIONS} onChange={updateError} />
            </>
          )}

          <div className="auto-note compact"><b>技术细节已自动生成</b><span>标识、输入输出格式、重试、测试和打包规范会随这些选择同步保存。</span></div>

          <button type="button" className="danger-button" onClick={onDelete}>删除此节点</button>
        </>
      )}
    </aside>
  );
}

function StudioWorkspace({
  initialStatus,
  selectedNode,
  setSelectedNode,
  revision,
  dirtyRevision,
  bumpRevision,
}: {
  initialStatus: StudioStatus;
  selectedNode: WorkflowNodeEntity | null;
  setSelectedNode: (node: WorkflowNodeEntity | null) => void;
  revision: number;
  dirtyRevision: number;
  bumpRevision: () => void;
}) {
  const context = useClientContext();
  const [status, setStatus] = useState(initialStatus);
  const [message, setMessage] = useState('所有更改尚未保存');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (dirtyRevision > 0) setMessage('有未保存更改');
  }, [dirtyRevision]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      loadStatus().then((next) => {
        setStatus((current) => {
          if (next.updated_at === current.updated_at) return current;
          if (next.state === 'building') setMessage('Agent 已接收发布事件，正在生成 Skill');
          if (next.state === 'waiting_user') setMessage(next.error || 'Agent 正在等待测试输入');
          if (next.state === 'packaged') setMessage(`打包完成：${next.zip_path || '请查看 exports/'}`);
          if (next.state === 'failed') setMessage(next.error || '打包失败，请查看状态文件');
          return next;
        });
      }).catch(() => undefined);
    }, 1500);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const start = context.document.getNode('start_0');
    if (start) setSelectedNode(start);
  }, [context, setSelectedNode]);

  const submit = async (publish: boolean) => {
    setBusy(true);
    try {
      const document = context.document.toJSON();
      const result = publish ? await publishWorkflow(document) : await saveWorkflow(document);
      setStatus(result.status);
      setMessage(publish ? '已发布，Agent 正在等待并准备打包' : `已保存 ${result.files?.length || 0} 个描述文件`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setBusy(false);
    }
  };

  const deleteSelected = () => {
    if (!selectedNode || selectedNode.flowNodeType === 'start') return;
    selectedNode.dispose();
    setSelectedNode(context.document.getNode('start_0') || null);
    bumpRevision();
  };

  return (
    <div className="studio-shell">
      <header className="topbar">
        <div className="brand-block">
          <span className="brand-mark">M</span>
          <div><strong>mate-skill</strong><small>可视化编排器 · FlowGram</small></div>
        </div>
        <div className="save-state">
          <span className={`status-dot status-${status.state}`} />
          <div><strong>{STATUS_LABELS[status.state]}</strong><small>{message}</small></div>
        </div>
        <div className="top-actions">
          <button type="button" className="secondary-button" disabled={busy} onClick={() => submit(false)}>保存描述</button>
          <button type="button" className="primary-button" disabled={busy} onClick={() => submit(true)}>发布并打包</button>
        </div>
      </header>
      <main className="studio-main">
        <section className="canvas-shell">
          <div className="canvas-caption"><span>流程画布</span><small>点击节点右侧“下一步”继续；条件节点的每个分支都能单独添加</small></div>
          <EditorRenderer className="flowgram-editor" />
        </section>
        <PropertyPanel node={selectedNode} revision={revision} onDelete={deleteSelected} />
      </main>
    </div>
  );
}

function LoadedStudio({ payload }: { payload: StudioPayload }) {
  const contextRef = useRef<FreeLayoutPluginContext | null>(null);
  const [selectedNode, setSelectedNode] = useState<WorkflowNodeEntity | null>(null);
  const [revision, setRevision] = useState(0);
  const [dirtyRevision, setDirtyRevision] = useState(0);
  const onSelect = useCallback((node: WorkflowNodeEntity) => {
    setSelectedNode(node);
    setRevision((value) => value + 1);
  }, []);
  const onDirty = useCallback(() => {
    setRevision((value) => value + 1);
    setDirtyRevision((value) => value + 1);
  }, []);
  const editorProps = useEditorProps(payload.document, onSelect, onDirty, contextRef);

  return (
    <FreeLayoutEditorProvider {...editorProps}>
      <StudioWorkspace
        initialStatus={payload.status}
        selectedNode={selectedNode}
        setSelectedNode={setSelectedNode}
        revision={revision}
        dirtyRevision={dirtyRevision}
        bumpRevision={() => setRevision((value) => value + 1)}
      />
    </FreeLayoutEditorProvider>
  );
}

export function StudioApp() {
  const [payload, setPayload] = useState<StudioPayload | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    loadWorkflow().then(setPayload).catch((reason) => setError(String(reason)));
  }, []);

  if (error) return <div className="boot-screen error"><strong>无法启动编排器</strong><pre>{error}</pre></div>;
  if (!payload) return <div className="boot-screen"><span className="spinner" /><strong>正在读取项目描述…</strong></div>;
  return <LoadedStudio payload={payload} />;
}

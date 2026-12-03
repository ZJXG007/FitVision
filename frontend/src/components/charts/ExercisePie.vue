
<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart } from 'echarts/charts'
import {
  TooltipComponent,
  LegendComponent,
  TitleComponent
} from 'echarts/components'
import type { EChartsOption } from 'echarts'
import type {
  TrainingRecord,
  ExerciseType
} from '../../types'
import { exerciseNames } from '../../utils/format'

use([
  CanvasRenderer,
  PieChart,
  TooltipComponent,
  LegendComponent,
  TitleComponent
])

const props = defineProps<{
  records: TrainingRecord[]
}>()

const option = computed<EChartsOption>(() => {
  const counts: Record<ExerciseType, number> = {
    squat: 0,
    pushup: 0,
    lunge: 0
  }

  props.records.forEach(record => {
    counts[record.exercise]++
  })

  const data = (
    Object.keys(counts) as ExerciseType[]
  ).map(type => ({
    name: exerciseNames[type],
    value: counts[type]
  }))

  return {
    color: [
      '#2dd4bf',
      '#60a5fa',
      '#a78bfa'
    ],

    title: {
      text: String(props.records.length),
      subtext: '训练次数',
      left: 'center',
      top: '32%',
      textStyle: {
        color: '#f1f5f9',
        fontSize: 30
      },
      subtextStyle: {
        color: '#94a3b8'
      }
    },

    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} 次 ({d}%)'
    },

    legend: {
      bottom: 5,
      textStyle: {
        color: '#94a3b8'
      }
    },

    series: [
      {
        name: '训练动作',
        type: 'pie',
        radius: ['48%', '72%'],
        center: ['50%', '43%'],
        avoidLabelOverlap: true,
        stillShowZeroSum: false,

        itemStyle: {
          borderRadius: 7,
          borderColor: '#151e2d',
          borderWidth: 3
        },

        label: {
          show: false
        },

        data
      }
    ]
  }
})
</script>

<template>
  <VChart
    class="chart"
    :option="option"
    autoresize
  />
</template>

<style scoped>
.chart {
  width: 100%;
  height: 320px;
}
</style>

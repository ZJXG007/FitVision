<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent
} from 'echarts/components'
import type { EChartsOption } from 'echarts'
import type { TrainingRecord } from '../../types'
import { formatDate } from '../../utils/format'

use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  TooltipComponent
])

const props = defineProps<{
  records: TrainingRecord[]
}>()

const option = computed<EChartsOption>(() => {
  const records = [...props.records].sort(
    (a, b) => a.started_at - b.started_at
  )

  return {
    backgroundColor: 'transparent',

    tooltip: {
      trigger: 'axis',
      backgroundColor: '#1e293b',
      borderColor: '#334155',
      textStyle: {
        color: '#f1f5f9'
      }
    },

    grid: {
      left: 45,
      right: 25,
      top: 30,
      bottom: 40
    },

    xAxis: {
      type: 'category',
      data: records.map(item => formatDate(item.started_at)),
      axisLabel: {
        color: '#94a3b8'
      },
      axisLine: {
        lineStyle: {
          color: '#334155'
        }
      }
    },

    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: {
        color: '#94a3b8'
      },
      splitLine: {
        lineStyle: {
          color: '#263449',
          type: 'dashed'
        }
      }
    },

    series: [
      {
        name: '训练评分',
        type: 'line',
        smooth: true,
        data: records.map(item => item.score),
        symbol: 'circle',
        symbolSize: 9,

        lineStyle: {
          color: '#2dd4bf',
          width: 3
        },

        itemStyle: {
          color: '#2dd4bf'
        },

        areaStyle: {
          color: 'rgba(45, 212, 191, 0.12)'
        }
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

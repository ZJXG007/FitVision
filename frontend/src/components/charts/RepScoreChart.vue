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

use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  TooltipComponent
])

const props = defineProps<{
  scores: number[]
}>()

const option = computed(() => ({
  backgroundColor: 'transparent',

  tooltip: {
    trigger: 'axis',
    backgroundColor: '#151e2d',
    borderColor: '#263449',
    textStyle: {
      color: '#f1f5f9'
    }
  },

  grid: {
    left: 45,
    right: 25,
    top: 35,
    bottom: 35
  },

  xAxis: {
    type: 'category',
    boundaryGap: false,
    data: props.scores.map(
      (_, index) => `第${index + 1}次`
    ),
    axisLabel: {
      color: '#94a3b8'
    },
    axisLine: {
      lineStyle: {
        color: '#263449'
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
      name: '单次模拟评分',
      type: 'line',
      smooth: true,
      data: props.scores,
      symbol: 'circle',
      symbolSize: 8,
      itemStyle: {
        color: '#2dd4bf'
      },
      lineStyle: {
        width: 3,
        color: '#2dd4bf'
      },
      areaStyle: {
        color: 'rgba(45, 212, 191, 0.10)'
      },
      label: {
        show: true,
        color: '#cbd5e1',
        position: 'top'
      }
    }
  ]
}))
</script>

<template>
  <VChart
    v-if="scores.length > 0"
    class="score-chart"
    :option="option"
    autoresize
  />

  <div v-else class="empty-chart">
    暂无单次动作评分数据
  </div>
</template>

<style scoped>
.score-chart {
  width: 100%;
  height: 300px;
}

.empty-chart {
  height: 250px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
  font-size: 14px;
}
</style>

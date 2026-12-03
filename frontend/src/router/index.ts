import { createRouter, createWebHistory } from 'vue-router'

import Dashboard from '../views/Dashboard.vue'
import Profile from '../views/Profile.vue'
import ExerciseSelect from '../views/ExerciseSelect.vue'
import Training from '../views/Training.vue'
import TrainingResult from '../views/TrainingResult.vue'
import History from '../views/History.vue'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard
  },
  {
    path: '/profile',
    name: 'Profile',
    component: Profile
  },
  {
    path: '/exercise',
    name: 'ExerciseSelect',
    component: ExerciseSelect
  },
  {
    path: '/training',
    name: 'Training',
    component: Training
  },
  {
    path: '/result',
    name: 'TrainingResult',
    component: TrainingResult
  },
  {
    path: '/history',
    name: 'History',
    component: History
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
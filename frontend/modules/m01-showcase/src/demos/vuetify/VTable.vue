<template>
  <v-table density="compact" striped="even" style="max-width: 520px">
    <thead>
      <tr><th>Phase</th><th class="text-end">Voltage</th><th class="text-end">Current</th></tr>
    </thead>
    <tbody>
      <tr v-for="(p, i) in ['L1', 'L2', 'L3']" :key="p">
        <td>{{ p }}</td><td class="text-end">{{ 230 + i }} V</td><td class="text-end">{{ 12 + i * 0.4 }} A</td>
      </tr>
    </tbody>
  </v-table>
</template>

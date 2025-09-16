document.addEventListener('DOMContentLoaded', () => {
  const data = window.chartData || {};

  // Detectar tema claro u oscuro para colores
  const isLightTheme = document.documentElement.classList.contains('light-theme');

  // Colores base para temas
  const colors = {
    light: {
      background: '#ffffff',
      text: '#222222',
      primary: '#f0b90b',
      secondary: '#4361ee',
      grid: '#e0e0e0',
      bar: '#f0b90b',
      line: '#4361ee',
    },
    dark: {
      background: '#1e1e2f',
      text: '#e0e0e0',
      primary: '#f0b90b',
      secondary: '#4361ee',
      grid: '#444466',
      bar: '#f0b90b',
      line: '#4361ee',
    }
  };

  const theme = isLightTheme ? colors.light : colors.dark;

  // Función para mostrar mensaje cuando no hay datos
  function showNoData(containerId, message) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = `
      <div class="no-data" role="alert" aria-live="polite">
        <div class="no-data-icon">📉</div>
        <div>${message}</div>
      </div>
    `;
  }

  // Gráfica 1: Usuarios por Evento (Bar Chart)
  function drawUsuariosPorEvento() {
    const containerId = 'usuariosPorEventoChart';
    const container = document.getElementById(containerId);
    if (!container) return;

    const usuarios = data.usuariosPorEvento || [];
    if (usuarios.length === 0) {
      showNoData(containerId, 'No hay datos de usuarios por evento.');
      return;
    }

    const x = usuarios.map(u => u.nombre_evento);
    const y = usuarios.map(u => u.total_usuarios);

    const trace = {
      x,
      y,
      type: 'bar',
      marker: {
        color: theme.bar,
        line: { width: 1, color: theme.primary }
      },
      hovertemplate: '%{x}<br>Usuarios: %{y}<extra></extra>'
    };

    const layout = {
      plot_bgcolor: theme.background,
      paper_bgcolor: theme.background,
      font: { color: theme.text },
      margin: { t: 30, b: 80, l: 50, r: 30 },
      xaxis: {
        tickangle: -45,
        tickfont: { size: 12 },
        gridcolor: theme.grid,
        zeroline: false,
      },
      yaxis: {
        title: 'Usuarios',
        gridcolor: theme.grid,
        zeroline: false,
        rangemode: 'tozero',
      },
      hovermode: 'closest',
    };

    Plotly.newPlot(containerId, [trace], layout, {responsive: true, displayModeBar: false});
  }

  // Gráfica 2: Eventos por Fecha (Line Chart)
  function drawEventosPorFecha() {
    const containerId = 'eventosPorFechaChart';
    const container = document.getElementById(containerId);
    if (!container) return;

    const eventos = data.eventosPorFecha || [];
    if (eventos.length === 0) {
      showNoData(containerId, 'No hay datos de eventos por fecha.');
      return;
    }

    const x = eventos.map(e => e.mes_anio);
    const y = eventos.map(e => e.total_eventos);

    const trace = {
      x,
      y,
      type: 'scatter',
      mode: 'lines+markers',
      line: { color: theme.line, width: 3 },
      marker: { size: 7, color: theme.primary },
      hovertemplate: '%{x}<br>Eventos: %{y}<extra></extra>'
    };

    const layout = {
      plot_bgcolor: theme.background,
      paper_bgcolor: theme.background,
      font: { color: theme.text },
      margin: { t: 30, b: 60, l: 50, r: 30 },
      xaxis: {
        title: 'Mes - Año',
        tickangle: -45,
        tickfont: { size: 12 },
        gridcolor: theme.grid,
        zeroline: false,
      },
      yaxis: {
        title: 'Eventos',
        gridcolor: theme.grid,
        zeroline: false,
        rangemode: 'tozero',
      },
      hovermode: 'closest',
    };

    Plotly.newPlot(containerId, [trace], layout, {responsive: true, displayModeBar: false});
  }

  // Gráfica 3: Usuarios Más Activos (Horizontal Bar Chart)
  function drawUsuariosActivos() {
    const containerId = 'usuariosActivosChart';
    const container = document.getElementById(containerId);
    if (!container) return;

    const usuarios = data.usuariosActivos || [];
    if (usuarios.length === 0) {
      showNoData(containerId, 'No hay datos de usuarios activos.');
      return;
    }

    // Ordenar para barras horizontales (mayor arriba)
    const sorted = usuarios.slice().sort((a,b) => b.eventos_asistidos - a.eventos_asistidos);
    const y = sorted.map(u => u.user_name);
    const x = sorted.map(u => u.eventos_asistidos);

    const trace = {
      x,
      y,
      type: 'bar',
      orientation: 'h',
      marker: {
        color: theme.secondary,
        line: { width: 1, color: theme.primary }
      },
      hovertemplate: '%{y}<br>Eventos asistidos: %{x}<extra></extra>'
    };

    const layout = {
      plot_bgcolor: theme.background,
      paper_bgcolor: theme.background,
      font: { color: theme.text },
      margin: { t: 30, b: 40, l: 120, r: 30 },
      xaxis: {
        title: 'Eventos asistidos',
        gridcolor: theme.grid,
        zeroline: false,
        rangemode: 'tozero',
      },
      yaxis: {
        autorange: 'reversed',
        tickfont: { size: 12 },
        gridcolor: theme.grid,
        zeroline: false,
      },
      hovermode: 'closest',
    };

    Plotly.newPlot(containerId, [trace], layout, {responsive: true, displayModeBar: false});
  }

  // Gráfica 4: Usuarios por Fecha de Inscripción (Area Chart)
  function drawUsuariosPorInscripcion() {
    const containerId = 'usuariosPorInscripcionChart';
    const container = document.getElementById(containerId);
    if (!container) return;

    const usuarios = data.usuariosPorInscripcion || [];
    if (usuarios.length === 0) {
      showNoData(containerId, 'No hay datos de usuarios por fecha de inscripción.');
      return;
    }

    const x = usuarios.map(u => u.fecha_inscripcion);
    const y = usuarios.map(u => u.total_usuarios);

    const trace = {
      x,
      y,
      type: 'scatter',
      mode: 'lines',
      fill: 'tozeroy',
      line: { color: theme.primary, width: 3 },
      hovertemplate: '%{x}<br>Usuarios: %{y}<extra></extra>'
    };

    const layout = {
      plot_bgcolor: theme.background,
      paper_bgcolor: theme.background,
      font: { color: theme.text },
      margin: { t: 30, b: 60, l: 50, r: 30 },
      xaxis: {
        title: 'Fecha de Inscripción',
        tickangle: -45,
        tickfont: { size: 12 },
        gridcolor: theme.grid,
        zeroline: false,
      },
      yaxis: {
        title: 'Usuarios',
        gridcolor: theme.grid,
        zeroline: false,
        rangemode: 'tozero',
      },
      hovermode: 'closest',
    };

    Plotly.newPlot(containerId, [trace], layout, {responsive: true, displayModeBar: false});
  }

  // Ejecutar todas las gráficas
  drawUsuariosPorEvento();
  drawEventosPorFecha();
  drawUsuariosActivos();
  drawUsuariosPorInscripcion();
});
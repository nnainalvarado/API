function filtrarCodigos(tipoSelect, codigoSelect) {
    const tipo = tipoSelect.value;
    for (const opt of codigoSelect.options) {
        if (!opt.value) continue;
        opt.style.display = (opt.getAttribute('data-tipo') === tipo) ? '' : 'none';
    }
    codigoSelect.value = '';
}

function verDetalles(prestamoId) {
    fetch(`/prestamos/detalles/${prestamoId}/`)
        .then(response => response.json())
        .then(data => {
            let html = `
                <div class="row">
                    <div class="col-md-6">
                        <h6><i class="fas fa-user"></i> Usuario</h6>
                        <p>${data.prestamo.usuario} (${data.prestamo.rut})</p>
                    </div>
                    <div class="col-md-6">
                        <h6><i class="fas fa-building"></i> Área</h6>
                        <p>${data.prestamo.area}</p>
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6">
                        <h6><i class="fas fa-calendar"></i> Fecha Entrega</h6>
                        <p>${data.prestamo.fechaEntrega}</p>
                    </div>
                    <div class="col-md-6">
                        <h6><i class="fas fa-calendar-check"></i> Fecha Devolución</h6>
                        <p>${data.prestamo.fechaDevolucion}</p>
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-12">
                        <h6><i class="fas fa-comment"></i> Motivo</h6>
                        <p>${data.prestamo.motivo}</p>
                    </div>
                </div>
                <hr>
                <h6><i class="fas fa-box"></i> Artículos Prestados</h6>
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>Tipo</th>
                                <th>Código</th>
                                <th>Nombre</th>
                                <th>Categoría</th>
                                <th>Cantidad</th>
                            </tr>
                        </thead>
                        <tbody>
            `;
            data.detalles.forEach(detalle => {
                html += `
                    <tr>
                        <td>${detalle.tipo}</td>
                        <td>${detalle.codigo}</td>
                        <td>${detalle.nombre}</td>
                        <td>${detalle.categoria}</td>
                        <td>${detalle.cantidad}</td>
                    </tr>
                `;
            });
            html += '</tbody></table></div>';
            document.getElementById('detallesContent').innerHTML = html;
            $('#modalDetalles').modal('show');
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error al cargar los detalles');
        });
}

function editarPrestamo(prestamoId) {
    document.getElementById('editarPrestamoId').value = prestamoId;
    $('#modalEditar').modal('show');
}

document.addEventListener('DOMContentLoaded', function() {
    const itemsDiv = document.getElementById('items-prestamo');
    function initItem(itemDiv) {
        const tipoSelect = itemDiv.querySelector('.tipo-articulo');
        const codigoSelect = itemDiv.querySelector('.codigo-barras-select');
        const cantidadInput = itemDiv.querySelector('input[name="cantidad"]');
        if (tipoSelect && codigoSelect) {
            tipoSelect.addEventListener('change', function() {
                filtrarCodigos(tipoSelect, codigoSelect);
            });
            filtrarCodigos(tipoSelect, codigoSelect);
        }
        if (codigoSelect && cantidadInput) {
            codigoSelect.addEventListener('change', function() {
                const option = codigoSelect.options[codigoSelect.selectedIndex];
                const stock = parseInt(option.getAttribute('data-stock') || '0');
                cantidadInput.max = stock;
                cantidadInput.title = `Stock disponible: ${stock}`;
            });
        }
        const removeBtn = itemDiv.querySelector('.remove-item');
        if (removeBtn) {
            removeBtn.style.display = (document.querySelectorAll('.item-prestamo').length > 1) ? '' : 'none';
            removeBtn.onclick = function() {
                itemDiv.remove();
                document.querySelectorAll('.item-prestamo .remove-item').forEach(function(btn) {
                    btn.style.display = (document.querySelectorAll('.item-prestamo').length > 1) ? '' : 'none';
                });
            };
        }
    }
    initItem(itemsDiv.querySelector('.item-prestamo'));
    document.getElementById('add-item').onclick = function() {
        const firstItem = itemsDiv.querySelector('.item-prestamo');
        const newItem = firstItem.cloneNode(true);
        newItem.querySelector('.tipo-articulo').selectedIndex = 0;
        newItem.querySelector('.codigo-barras-select').selectedIndex = 0;
        newItem.querySelector('input[name="cantidad"]').value = '';
        initItem(newItem);
        itemsDiv.appendChild(newItem);
        document.querySelectorAll('.item-prestamo .remove-item').forEach(function(btn) {
            btn.style.display = (document.querySelectorAll('.item-prestamo').length > 1) ? '' : 'none';
        });
    };
});

document.querySelectorAll('input[name="buscar_rut"], input[name="buscar_nombre"], input[name="buscar_area"]').forEach(function(input) {
    input.addEventListener('input', function(e) {
        if (input.name === "buscar_rut") {
            input.value = input.value.replace(/[^0-9kK\-\.]/g, '');
        } else if (input.name === "buscar_nombre") {
            input.value = input.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/g, '');
        } else if (input.name === "buscar_area") {
            input.value = input.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚüÜñÑ0-9\s]/g, '');
        }
    });
});

document.getElementById('prestamo-form').onsubmit = function() {
    const usuario = this.querySelector('select[name="id_usuario"]').value;
    const area = this.querySelector('input[name="areaDestino"]').value.trim();
    const motivo = this.querySelector('input[name="motivo"]').value.trim();
    const fechaEntrega = this.querySelector('input[name="fechaEntrega"]').value;
    const fechaDevolucion = this.querySelector('input[name="fechaDevolucion"]').value;
    let valido = true;
    if (!usuario || !area || !motivo || !fechaEntrega || !fechaDevolucion) {
        alert('Todos los campos son obligatorios.');
        valido = false;
    }
    document.querySelectorAll('.item-prestamo').forEach(function(item) {
        const tipo = item.querySelector('.tipo-articulo').value;
        const codigo = item.querySelector('.codigo-barras-select').value;
        const cantidad = item.querySelector('input[name="cantidad"]').value;
        if (!tipo || !codigo || !cantidad) {
            alert('Debe completar todos los campos de los artículos.');
            valido = false;
        }
    });
    return valido;
};
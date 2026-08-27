const input = document.getElementById("archivo");
const boton = document.getElementById("btnConvertir");
const lista = document.getElementById("listaArchivos");
const estado = document.getElementById("estado");
const dropZone = document.getElementById("dropZone");
const limpiar = document.getElementById("btnLimpiar");
const hojasPanel = document.getElementById("hojasPanel");
const listaHojas = document.getElementById("listaHojas");
const btnTodas = document.getElementById("btnTodas");
const modoTodo = document.getElementById("modoTodo");
const modoSeleccion = document.getElementById("modoSeleccion");
let archivos = [];
let selectionMode = "all";

async function addFiles(newFiles) {
    const nuevos = Array.from(newFiles).filter(archivo => !archivos.some(item => item.file.name === archivo.name && item.file.size === archivo.size));
    const detalles = await Promise.all(nuevos.map(async file => {
        const formData = new FormData();
        formData.append("file", file);
        const response = await fetch("/api/sheets", { method: "POST", body: formData });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "No se pudieron leer las hojas.");
        return { file, sheets: result.sheets, selected: [...result.sheets] };
    }));
    archivos = [...archivos, ...detalles];
    renderFiles();
}

function renderFiles() {
    lista.innerHTML = "";
    archivos.forEach((item, index) => {
        const fileItem = document.createElement("div");
        fileItem.className = "file-item";
        fileItem.innerHTML = `<span class="file-number">${String(index + 1).padStart(2, "0")}</span><span class="file-name"></span><span class="file-size">${(item.file.size / 1024).toFixed(1)} KB</span><button class="remove-file" type="button" data-index="${index}" aria-label="Quitar archivo">×</button>`;
        fileItem.querySelector(".file-name").textContent = item.file.name;
        lista.appendChild(fileItem);
    });
    listaHojas.innerHTML = "";
    archivos.forEach((item, fileIndex) => {
        const group = document.createElement("fieldset");
        group.className = "sheet-group";
        group.innerHTML = `<legend>${item.file.name}</legend>`;
        item.sheets.forEach((sheet, sheetIndex) => {
            const label = document.createElement("label");
            label.className = "sheet-option page-card selected";
            label.innerHTML = `<input type="checkbox" data-file="${fileIndex}" data-sheet="${sheetIndex}" checked><span class="page-check">✓</span><span class="page-preview"><span class="preview-bar"></span><span></span><span></span><span></span></span><span class="page-number">${sheetIndex + 1}</span><span class="page-name"></span>`;
            label.querySelector(".page-name").textContent = sheet;
            group.appendChild(label);
        });
        listaHojas.appendChild(group);
    });
    listaHojas.querySelectorAll("input[type=checkbox]").forEach(input => { input.disabled = selectionMode === "all"; });
    hojasPanel.hidden = !archivos.length;
    const count = archivos.length;
    estado.textContent = count ? `${count} archivo${count === 1 ? "" : "s"} listo${count === 1 ? "" : "s"}` : "Aún no hay archivos seleccionados";
    boton.disabled = !count;
    limpiar.disabled = !count;
    boton.querySelector("span").textContent = count >= 2 ? "Convertir y unir" : "Convertir archivo";
}

input.addEventListener("change", () => {
    addFiles(input.files).catch(error => { estado.textContent = error.message; });
    input.value = "";
});

["dragenter", "dragover"].forEach(eventName => dropZone.addEventListener(eventName, event => {
    event.preventDefault();
    dropZone.classList.add("dragging");
}));
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragging"));
dropZone.addEventListener("drop", event => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
    addFiles(event.dataTransfer.files).catch(error => { estado.textContent = error.message; });
});

listaHojas.addEventListener("change", event => {
    const checkbox = event.target.closest("input[type=checkbox]");
    if (!checkbox) return;
    const file = archivos[Number(checkbox.dataset.file)];
    const sheet = file.sheets[Number(checkbox.dataset.sheet)];
    file.selected = checkbox.checked ? [...file.selected, sheet] : file.selected.filter(name => name !== sheet);
    checkbox.closest(".page-card").classList.toggle("selected", checkbox.checked);
});

function setSelectionMode(mode) {
    selectionMode = mode;
    modoTodo.classList.toggle("active", mode === "all");
    modoSeleccion.classList.toggle("active", mode === "selected");
    listaHojas.querySelectorAll("input[type=checkbox]").forEach(input => { input.disabled = mode === "all"; });
}

modoTodo.addEventListener("click", () => {
    archivos.forEach(item => { item.selected = [...item.sheets]; });
    listaHojas.querySelectorAll("input[type=checkbox]").forEach(input => { input.checked = true; });
    setSelectionMode("all");
});

modoSeleccion.addEventListener("click", () => setSelectionMode("selected"));

btnTodas.addEventListener("click", () => {
    archivos.forEach(item => { item.selected = [...item.sheets]; });
    listaHojas.querySelectorAll("input[type=checkbox]").forEach(input => { input.checked = true; });
    setSelectionMode("all");
});

lista.addEventListener("click", (event) => {
    const button = event.target.closest(".remove-file");
    if (button) { archivos.splice(Number(button.dataset.index), 1); renderFiles(); }
});

limpiar.addEventListener("click", () => {
    archivos = [];
    renderFiles();
    estado.textContent = "Lista limpia. Puedes añadir nuevos archivos";
});

boton.addEventListener("click", async () => {
    const formData = new FormData();
    if (archivos.some(item => item.selected.length === 0)) {
        estado.textContent = "Selecciona al menos una hoja por archivo";
        return;
    }
    archivos.forEach(item => formData.append("files", item.file));
    const selectedSheets = selectionMode === "all" ? archivos.map(item => item.sheets) : archivos.map(item => item.selected);
    formData.append("sheet_selection", JSON.stringify(selectedSheets));
    boton.disabled = true;
    boton.classList.add("loading");
    estado.textContent = "Procesando tus archivos...";
    try {
        const response = await fetch("/api/convert", { method: "POST", body: formData });
        if (!response.ok) { const result = await response.json(); throw new Error(result.error || "No se pudo completar la conversión."); }
        const url = URL.createObjectURL(await response.blob());
        const download = document.createElement("a");
        download.href = url; download.download = archivos.length >= 2 ? "excel-consolidado.pdf" : "excel-convertido.pdf"; download.click(); URL.revokeObjectURL(url);
        estado.textContent = "PDF generado y descargado";
    } catch (error) { estado.textContent = error.message; }
    finally { boton.classList.remove("loading"); boton.disabled = archivos.length === 0; }
});

renderFiles();
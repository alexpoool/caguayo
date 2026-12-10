import { useState, useEffect, useMemo } from "react";
import { useSearchParams, useNavigate, useLocation } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Wallet,
  Edit,
  Trash2,
  ArrowLeft,
  Search,
  CreditCard,
  User,
  Banknote,
  Hash,
  AlertCircle,
  RefreshCw,
  Landmark,
  Type,
  Globe,
} from "lucide-react";
import toast from "react-hot-toast";
import { nombreMostrado } from "@/utils/nombre";
import {
  Button,
  Input,
  Label,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  ConfirmModal,
  FormModal,
  CreateButton,
  IconButton,
  MobileRecordCard,
} from "@/shared/ui/components";
import type { Cuenta } from "../domain/terceros";
import type { CasosUsoTerceros } from "../application/casos-uso";

const CUENTA_CLIENTE_FORM_ID = "cuenta-cliente-form";

export function CuentasClientePage({ casosUso }: { casosUso: CasosUsoTerceros }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const idClienteParam = searchParams.get("cliente") || searchParams.get("proveedor");
  const idCliente = idClienteParam ? Number(idClienteParam) : null;
  const esProveedor = Boolean(searchParams.get("proveedor"));
  const volverA = location.pathname.startsWith('/compra')
    ? '/compra'
    : location.pathname.startsWith('/terceros')
      ? (esProveedor ? '/terceros/proveedores' : '/clientes')
      : '/venta';

  const [view, setView] = useState<"list" | "form">("list");
  const [editingCuenta, setEditingCuenta] = useState<Cuenta | null>(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    title: string;
    message: string;
    onConfirm: () => void;
    type: "danger" | "warning" | "info";
  }>({
    isOpen: false,
    title: "",
    message: "",
    onConfirm: () => {},
    type: "danger",
  });

  const [formData, setFormData] = useState({
    id_moneda: undefined as number | undefined,
    id_tipo_cuenta: undefined as number | undefined,
    titular: "",
    banco: "",
    sucursal: undefined as number | undefined,
    numero_cuenta: "",
    direccion: "",
  });
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});

  const titulo = esProveedor ? "Cuentas del Proveedor" : "Cuentas del Cliente";

  const { data: clienteInfo } = useQuery({
    queryKey: ["cliente", idCliente],
    queryFn: () => (idCliente ? casosUso.obtenerCliente(idCliente) : null),
    enabled: Boolean(idCliente),
  });
  const nombreCliente = nombreMostrado(clienteInfo);

  useEffect(() => {
    if (view === "form" && !editingCuenta && nombreCliente) {
      setFormData((prev) =>
        prev.titular.trim().length > 0
          ? prev
          : { ...prev, titular: nombreCliente },
      );
    }
  }, [view, editingCuenta, nombreCliente]);

  const { data: cuentas = [], isLoading, isError, error, refetch } = useQuery({
    queryKey: ["cuentas_cliente", idCliente],
    queryFn: () =>
      idCliente ? casosUso.listarCuentasCliente(idCliente) : Promise.resolve([] as Cuenta[]),
    enabled: Boolean(idCliente),
  });

  const { data: monedas = [] } = useQuery({
    queryKey: ["monedas"],
    queryFn: () => casosUso.listarMonedas(),
  });

  const { data: tiposCuenta = [] } = useQuery({
    queryKey: ["tipos-cuenta"],
    queryFn: () => casosUso.listarTiposCuenta(),
  });

  const getTipoCuentaNombre = (cuenta: Cuenta) =>
    tiposCuenta.find((tipo) => tipo.id_tipo_cuenta === cuenta.id_tipo_cuenta)?.nombre || "-";

  const filteredCuentas = useMemo(() => {
    if (!searchTerm) return cuentas;
    const term = searchTerm.toLowerCase();
    return cuentas.filter(
      (c) =>
        (c.titular && c.titular.toLowerCase().includes(term)) ||
        (c.banco && c.banco.toLowerCase().includes(term)) ||
        (c.numero_cuenta && c.numero_cuenta.toLowerCase().includes(term))
    );
  }, [cuentas, searchTerm]);

  const createMutation = useMutation({
    mutationFn: (data: Partial<Cuenta>) => casosUso.crearCuenta(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["cuentas_cliente", idCliente] });
      toast.success("Cuenta creada correctamente");
      setView("list");
      resetForm();
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : "Error al crear cuenta");
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Cuenta> }) =>
      casosUso.actualizarCuenta(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["cuentas_cliente", idCliente] });
      toast.success("Cuenta actualizada correctamente");
      setView("list");
      setEditingCuenta(null);
      resetForm();
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : "Error al actualizar cuenta");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => casosUso.eliminarCuenta(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["cuentas_cliente", idCliente] });
      toast.success("Cuenta eliminada correctamente");
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : "Error al eliminar cuenta");
    },
  });

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {};
    if (!formData.titular || formData.titular.trim().length < 1) {
      errors.titular = "El titular es requerido";
    }
    if (!formData.banco || formData.banco.trim().length < 1) {
      errors.banco = "El banco es requerido";
    }
    if (!formData.numero_cuenta || formData.numero_cuenta.trim().length < 1) {
      errors.numero_cuenta = "El número de cuenta es requerido";
    }
    if (!formData.direccion || formData.direccion.trim().length < 1) {
      errors.direccion = "La dirección es requerida";
    }
    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) {
      toast.error("Por favor corrija los errores del formulario");
      return;
    }

    const data = {
      ...formData,
      id_cliente: idCliente ?? undefined,
      titular: formData.titular.trim(),
      banco: formData.banco.trim(),
      numero_cuenta: formData.numero_cuenta.trim(),
      direccion: formData.direccion.trim(),
      sucursal: formData.sucursal,
    };

    if (editingCuenta && editingCuenta.id_cuenta) {
      updateMutation.mutate({ id: editingCuenta.id_cuenta, data });
    } else {
      createMutation.mutate(data);
    }
  };

  const resetForm = () => {
    setFormData({
      id_moneda: undefined,
      id_tipo_cuenta: undefined,
      titular: "",
      banco: "",
      sucursal: undefined,
      numero_cuenta: "",
      direccion: "",
    });
    setFormErrors({});
  };

  const handleEdit = (cuenta: Cuenta) => {
    setEditingCuenta(cuenta);
    setFormData({
      id_moneda: cuenta.id_moneda,
      id_tipo_cuenta: cuenta.id_tipo_cuenta,
      titular: cuenta.titular,
      banco: cuenta.banco,
      sucursal: cuenta.sucursal,
      numero_cuenta: cuenta.numero_cuenta || "",
      direccion: cuenta.direccion,
    });
    setView("form");
  };

  const handleEliminar = (cuenta: Cuenta) => {
    setConfirmModal({
      isOpen: true,
      title: "¿Eliminar cuenta?",
      message: `¿Está seguro que desea eliminar la cuenta "${cuenta.titular}" - ${cuenta.banco}? Esta acción no se puede deshacer.`,
      onConfirm: () => cuenta.id_cuenta && deleteMutation.mutate(cuenta.id_cuenta),
      type: "danger",
    });
  };

  const getMonedaNombre = (cuenta: Cuenta) => {
    if (cuenta.id_moneda) {
      const moneda = monedas.find((m) => m.id_moneda === cuenta.id_moneda);
      if (moneda) return moneda.denominacion;
    }
    return "-";
  };

  const closeForm = () => {
    setView("list");
    setEditingCuenta(null);
    resetForm();
  };

  const isSaving = createMutation.isPending || updateMutation.isPending;

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4">
        <div className="p-4 bg-gradient-to-br from-emerald-100 to-brand-100 rounded-full animate-pulse">
          <Wallet className="h-12 w-12 text-emerald-600 animate-spin" />
        </div>
        <div className="text-gray-600 font-medium">Cargando cuentas...</div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center bg-red-50 border border-red-200 rounded-md p-4">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <p className="font-bold text-lg mb-2 text-red-700">Error al cargar cuentas</p>
          <p className="text-red-600 mb-4">
            {error instanceof Error ? error.message : "Error desconocido"}
          </p>
          <Button
            onClick={() => refetch()}
            className="gap-2 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white"
          >
            <RefreshCw className="h-4 w-4" />
            Reintentar
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-emerald-500 to-brand-600 rounded shadow-lg animate-bounce-subtle">
            <Wallet className="h-5 w-5 text-white" />
          </div>
          <div className="flex items-baseline">
            <h1 className="text-xl font-bold text-gray-900">{titulo}</h1>
            <p className="text-sm text-gray-500 ml-3 hidden sm:block">
              {nombreCliente || `ID #${idCliente}`} · {cuentas.length} cuenta(s)
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            onClick={() => navigate(volverA)}
            className="gap-2 hover:scale-105 transition-transform"
          >
            <ArrowLeft className="h-4 w-4" />
            Volver
          </Button>
          <CreateButton label="Nueva Cuenta" onClick={() => { resetForm(); setEditingCuenta(null); setView("form"); }} />
        </div>
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <Input
          placeholder="Buscar por titular, banco o número..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="pl-10"
        />
      </div>

      <div className="space-y-3 md:hidden">
        {filteredCuentas.length === 0 ? (
          <div className="rounded-xl border border-gray-200 bg-white py-10 text-center text-gray-500">
            <Wallet className="mx-auto mb-3 h-10 w-10 text-gray-300" />
            <p className="font-medium">No se encontraron cuentas</p>
            <p className="mt-1 text-sm">Comience creando una nueva cuenta bancaria</p>
            <div className="mt-4 flex justify-center">
              <CreateButton label="Crear Cuenta" onClick={() => { resetForm(); setEditingCuenta(null); setView("form"); }} />
            </div>
          </div>
        ) : (
          filteredCuentas.map((cuenta) => (
            <MobileRecordCard
              key={cuenta.id_cuenta}
              title={cuenta.titular}
              subtitle={cuenta.banco}
              icon={<Wallet className="h-4 w-4" />}
              badges={
                <span className="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700">
                  <CreditCard className="h-3 w-3" />
                  {getMonedaNombre(cuenta)}
                </span>
              }
              fields={[
                { label: 'Núm. cuenta', value: cuenta.numero_cuenta },
                { label: 'Tipo de cuenta', value: getTipoCuentaNombre(cuenta) },
                { label: 'Sucursal', value: cuenta.sucursal || '-' },
                { label: 'Banco', value: cuenta.banco },
              ]}
              onOpen={() => handleEdit(cuenta)}
              openLabel={`Editar cuenta de ${cuenta.titular}`}
              actions={
                <>
                  <IconButton
                    label="Editar cuenta"
                    icon={<Edit className="h-4 w-4" />}
                    className="text-brand-600"
                    onClick={() => handleEdit(cuenta)}
                  />
                  <IconButton
                    label="Eliminar cuenta"
                    icon={<Trash2 className="h-4 w-4" />}
                    variant="danger"
                    onClick={() => handleEliminar(cuenta)}
                  />
                </>
              }
            />
          ))
        )}
      </div>

      <Card className="hidden overflow-hidden hover:shadow-lg transition-shadow duration-300 md:block">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader className="bg-gradient-to-r from-emerald-50 to-brand-50">
              <TableRow>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <User className="h-4 w-4 text-brand-500" />
                    Titular
                  </div>
                </TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <Landmark className="h-4 w-4 text-orange-500" />
                    Banco
                  </div>
                </TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <CreditCard className="h-4 w-4 text-brand-500" />
                    Núm. Cuenta
                  </div>
                </TableHead>
                <TableHead>Tipo de cuenta</TableHead>
                <TableHead>Sucursal</TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <Banknote className="h-4 w-4 text-brand-500" />
                    Moneda
                  </div>
                </TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredCuentas.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center py-12">
                    <div className="flex flex-col items-center justify-center text-gray-400">
                      <div className="p-4 bg-gray-50 rounded-full mb-4">
                        <Wallet className="h-12 w-12 text-gray-300" />
                      </div>
                      <p className="text-lg font-medium mb-2">No se encontraron cuentas</p>
                      <p className="text-sm mb-4">Comience creando una nueva cuenta bancaria</p>
                      <CreateButton label="Crear Cuenta" onClick={() => { resetForm(); setEditingCuenta(null); setView("form"); }} />
                    </div>
                  </TableCell>
                </TableRow>
              ) : (
                filteredCuentas.map((cuenta) => (
                  <TableRow key={cuenta.id_cuenta} className="hover:bg-gray-50 transition-colors">
                    <TableCell className="font-semibold">{cuenta.titular}</TableCell>
                    <TableCell>{cuenta.banco}</TableCell>
                    <TableCell>
                      <span className="font-mono text-sm">{cuenta.numero_cuenta}</span>
                    </TableCell>
                    <TableCell>{getTipoCuentaNombre(cuenta)}</TableCell>
                    <TableCell>{cuenta.sucursal || "-"}</TableCell>
                    <TableCell>{getMonedaNombre(cuenta)}</TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-2">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEdit(cuenta)}
                          className="text-brand-600 hover:bg-brand-50 hover:scale-110 transition-all"
                          title="Editar"
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEliminar(cuenta)}
                          className="text-red-600 hover:bg-red-50 hover:scale-110 transition-all"
                          title="Eliminar"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </Card>

      <ConfirmModal
        isOpen={confirmModal.isOpen}
        onClose={() => setConfirmModal({ ...confirmModal, isOpen: false })}
        onConfirm={confirmModal.onConfirm}
        title={confirmModal.title}
        message={confirmModal.message}
        type={confirmModal.type}
      />

      <FormModal
        isOpen={view === "form"}
        onClose={closeForm}
        title={editingCuenta ? "Editar Cuenta" : "Nueva Cuenta"}
        subtitle={
          editingCuenta
            ? "Actualice la información de la cuenta"
            : "Complete los datos para crear una nueva cuenta bancaria"
        }
        icon={<Wallet className="h-6 w-6" />}
        size="lg"
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={closeForm}
              disabled={isSaving}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              form={CUENTA_CLIENTE_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-emerald-500 to-brand-600 hover:from-emerald-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
            >
              {editingCuenta ? "Actualizar" : "Guardar"}
            </Button>
          </>
        }
      >
        <form id={CUENTA_CLIENTE_FORM_ID} onSubmit={handleSubmit}>
          <Card className="border-0 shadow-none">
            <CardHeader className="border-b bg-gradient-to-r from-emerald-50 to-brand-50">
              <CardTitle className="flex items-center gap-2">
                <div className="p-2 bg-gradient-to-br from-emerald-500 to-brand-600 rounded-lg">
                  <CreditCard className="h-5 w-5 text-white" />
                </div>
                Información de la cuenta de:{" "}
                {nombreCliente || (esProveedor ? "Proveedor" : "Cliente")}
              </CardTitle>
            </CardHeader>
            <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-6">
              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <Banknote className="h-5 w-5 text-brand-500" />
                  Moneda
                </Label>
                <select
                  className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                  value={formData.id_moneda || ""}
                  onChange={(e) =>
                    setFormData({ ...formData, id_moneda: parseInt(e.target.value) || undefined })
                  }
                >
                  <option value="">Seleccione una moneda</option>
                  {monedas.map((m: any) => (
                    <option key={m.id_moneda} value={m.id_moneda}>
                      {m.denominacion}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">Tipo de cuenta</Label>
                <select
                  className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                  value={formData.id_tipo_cuenta ?? ""}
                  onChange={(e) => setFormData({ ...formData, id_tipo_cuenta: e.target.value ? Number(e.target.value) : undefined })}
                >
                  <option value="">Seleccione un tipo de cuenta</option>
                  {tiposCuenta.map((tipo) => (
                    <option key={tipo.id_tipo_cuenta} value={tipo.id_tipo_cuenta}>{tipo.nombre}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <User className="h-5 w-5 text-green-500" />
                  Titular *
                </Label>
                <Input
                  type="text"
                  value={formData.titular}
                  onChange={(e) => setFormData({ ...formData, titular: e.target.value })}
                  className={`mt-1 ${formErrors.titular ? "border-red-500" : ""}`}
                  placeholder="Nombre del titular"
                />
                {formErrors.titular && (
                  <p className="text-red-500 text-sm">{formErrors.titular}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <Landmark className="h-5 w-5 text-orange-500" />
                  Banco *
                </Label>
                <Input
                  type="text"
                  value={formData.banco}
                  onChange={(e) => setFormData({ ...formData, banco: e.target.value })}
                  className={`mt-1 ${formErrors.banco ? "border-red-500" : ""}`}
                  placeholder="Nombre del banco"
                />
                {formErrors.banco && (
                  <p className="text-red-500 text-sm">{formErrors.banco}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <Hash className="h-5 w-5 text-brand-500" />
                  Número de Cuenta *
                </Label>
                <Input
                  type="text"
                  value={formData.numero_cuenta}
                  onChange={(e) => setFormData({ ...formData, numero_cuenta: e.target.value })}
                  className={`mt-1 ${formErrors.numero_cuenta ? "border-red-500" : ""}`}
                  placeholder="Número de cuenta"
                />
                {formErrors.numero_cuenta && (
                  <p className="text-red-500 text-sm">{formErrors.numero_cuenta}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <Type className="h-5 w-5 text-gray-500" />
                  Sucursal
                </Label>
                <Input
                  type="number"
                  value={formData.sucursal || ""}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      sucursal: e.target.value ? parseInt(e.target.value) : undefined,
                    })
                  }
                  className="mt-1"
                  placeholder="Número de sucursal (opcional)"
                />
              </div>

              <div className="md:col-span-2 space-y-2">
                <Label className="flex items-center gap-2 text-gray-700">
                  <Globe className="h-5 w-5 text-brand-500" />
                  Dirección *
                </Label>
                <Input
                  type="text"
                  value={formData.direccion}
                  onChange={(e) => setFormData({ ...formData, direccion: e.target.value })}
                  className={`mt-1 ${formErrors.direccion ? "border-red-500" : ""}`}
                  placeholder="Dirección de la cuenta"
                />
                {formErrors.direccion && (
                  <p className="text-red-500 text-sm">{formErrors.direccion}</p>
                )}
              </div>
            </CardContent>
          </Card>
        </form>
      </FormModal>
    </div>
  );
}
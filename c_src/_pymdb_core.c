#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <string.h>
#include "mdbtools.h"

/* Exceptions */
static PyObject *MdbError;
static PyObject *MdbDatabaseError;
static PyObject *MdbOperationalError;

/* Handle wrapper structure */
typedef struct {
    PyObject_HEAD
    MdbHandle *mdb;
    char *filepath;
} MdbHandleObject;

static void MdbHandle_dealloc(MdbHandleObject *self);
static PyObject *MdbHandle_new(PyTypeObject *type, PyObject *args, PyObject *kwds);

/* Forward declare the type */
static PyTypeObject MdbHandleType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    "_pymdb_core.Handle",
    sizeof(MdbHandleObject),
    0,
    (destructor)MdbHandle_dealloc,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    Py_TPFLAGS_DEFAULT,
    "MDB Database Handle",
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    (newfunc)MdbHandle_new
};

/* pymdb_core.open(filepath) */
static PyObject *
pymdb_open(PyObject *self, PyObject *args)
{
    const char *filepath;
    MdbHandleObject *handle_obj;
    MdbHandle *mdb;

    if (!PyArg_ParseTuple(args, "s", &filepath)) {
        return NULL;
    }

    mdb = mdb_open(filepath, MDB_NOFLAGS);
    if (!mdb) {
        PyErr_SetString(MdbDatabaseError, "Failed to open MDB/ACCDB file");
        return NULL;
    }

    mdb_init_backends(mdb);
    if (!mdb_read_catalog(mdb, MDB_ANY)) {
        mdb_close(mdb);
        PyErr_SetString(MdbDatabaseError, "Failed to read MDB catalog");
        return NULL;
    }

    handle_obj = PyObject_New(MdbHandleObject, &MdbHandleType);
    if (!handle_obj) {
        mdb_close(mdb);
        return NULL;
    }

    handle_obj->mdb = mdb;
    handle_obj->filepath = _strdup(filepath);
    return (PyObject *)handle_obj;
}

/* pymdb_core.close(handle) */
static PyObject *
pymdb_close(PyObject *self, PyObject *args)
{
    PyObject *handle_arg;
    MdbHandleObject *handle_obj;

    if (!PyArg_ParseTuple(args, "O!", &MdbHandleType, &handle_arg)) {
        return NULL;
    }

    handle_obj = (MdbHandleObject *)handle_arg;
    if (handle_obj->mdb) {
        mdb_close(handle_obj->mdb);
        handle_obj->mdb = NULL;
    }

    Py_RETURN_NONE;
}

/* pymdb_core.list_tables(handle, include_system=True) */
static PyObject *
pymdb_list_tables(PyObject *self, PyObject *args)
{
    PyObject *handle_arg;
    MdbHandleObject *handle_obj;
    int include_system = 1;
    PyObject *list;
    guint i;

    if (!PyArg_ParseTuple(args, "O!|i", &MdbHandleType, &handle_arg, &include_system)) {
        return NULL;
    }

    handle_obj = (MdbHandleObject *)handle_arg;
    if (!handle_obj->mdb) {
        PyErr_SetString(MdbOperationalError, "Database handle is closed");
        return NULL;
    }

    list = PyList_New(0);
    if (!list) return NULL;

    for (i = 0; i < handle_obj->mdb->num_catalog; i++) {
        MdbCatalogEntry *entry = g_ptr_array_index(handle_obj->mdb->catalog, i);
        if (entry->object_type == MDB_TABLE) {
            int is_sys = mdb_is_system_table(entry);
            if (!include_system && is_sys) {
                continue;
            }
            PyObject *name_str = PyUnicode_FromString(entry->object_name);
            if (name_str) {
                PyList_Append(list, name_str);
                Py_DECREF(name_str);
            }
        }
    }

    return list;
}

/* pymdb_core.get_columns(handle, table_name) */
static PyObject *
pymdb_get_columns(PyObject *self, PyObject *args)
{
    PyObject *handle_arg;
    MdbHandleObject *handle_obj;
    const char *table_name;
    MdbTableDef *table;
    PyObject *list;
    guint i;

    if (!PyArg_ParseTuple(args, "O!s", &MdbHandleType, &handle_arg, &table_name)) {
        return NULL;
    }

    handle_obj = (MdbHandleObject *)handle_arg;
    if (!handle_obj->mdb) {
        PyErr_SetString(MdbOperationalError, "Database handle is closed");
        return NULL;
    }

    table = mdb_read_table_by_name(handle_obj->mdb, (gchar *)table_name, MDB_TABLE);
    if (!table) {
        PyErr_SetString(MdbOperationalError, "Table not found");
        return NULL;
    }

    mdb_read_columns(table);

    list = PyList_New(0);
    if (!list) {
        mdb_free_tabledef(table);
        return NULL;
    }

    for (i = 0; i < table->num_cols; i++) {
        MdbColumn *col = g_ptr_array_index(table->columns, i);
        PyObject *dict = PyDict_New();
        if (dict) {
            PyDict_SetItemString(dict, "name", PyUnicode_FromString(col->name));
            PyDict_SetItemString(dict, "type", PyLong_FromLong(col->col_type));
            PyDict_SetItemString(dict, "size", PyLong_FromLong(col->col_size));
            PyDict_SetItemString(dict, "is_fixed", PyBool_FromLong(col->is_fixed));
            PyList_Append(list, dict);
            Py_DECREF(dict);
        }
    }

    mdb_free_tabledef(table);
    return list;
}

/* pymdb_core.read_table(handle, table_name) */
static PyObject *
pymdb_read_table(PyObject *self, PyObject *args)
{
    PyObject *handle_arg;
    MdbHandleObject *handle_obj;
    const char *table_name;
    MdbTableDef *table;
    PyObject *rows_list;
    guint i, j;
    void **bind_ptrs;
    int *lens;

    if (!PyArg_ParseTuple(args, "O!s", &MdbHandleType, &handle_arg, &table_name)) {
        return NULL;
    }

    handle_obj = (MdbHandleObject *)handle_arg;
    if (!handle_obj->mdb) {
        PyErr_SetString(MdbOperationalError, "Database handle is closed");
        return NULL;
    }

    table = mdb_read_table_by_name(handle_obj->mdb, (gchar *)table_name, MDB_TABLE);
    if (!table) {
        PyErr_SetString(MdbOperationalError, "Table not found");
        return NULL;
    }

    mdb_read_columns(table);

    bind_ptrs = PyMem_Malloc(table->num_cols * sizeof(void *));
    lens = PyMem_Malloc(table->num_cols * sizeof(int));

    if (!bind_ptrs || !lens) {
        PyMem_Free(bind_ptrs);
        PyMem_Free(lens);
        mdb_free_tabledef(table);
        PyErr_NoMemory();
        return NULL;
    }

    /* Allocate bind buffers for each column */
    for (i = 0; i < table->num_cols; i++) {
        MdbColumn *col = g_ptr_array_index(table->columns, i);
        int buf_size = col->col_size + 1024;
        if (buf_size < 8192) buf_size = 8192;
        /* For memo fields, allocate much larger buffer since memo data can be very large */
        if (col->col_type == MDB_MEMO) {
            buf_size = 1048576;  /* 1MB for memo fields */
        }
        bind_ptrs[i] = PyMem_Malloc(buf_size);
        memset(bind_ptrs[i], 0, buf_size);
        lens[i] = 0;
        mdb_bind_column(table, i + 1, bind_ptrs[i], &lens[i]);
    }
    
    /* Set mdb bind size to match our largest buffer to prevent snprintf overflow */
    mdb_set_bind_size(handle_obj->mdb, 1048576);

    rows_list = PyList_New(0);
    if (!rows_list) {
        goto cleanup;
    }

    mdb_rewind_table(table);

    while (mdb_fetch_row(table)) {
        PyObject *row_tuple = PyTuple_New(table->num_cols);
        if (!row_tuple) continue;

        for (j = 0; j < table->num_cols; j++) {
            MdbColumn *col = g_ptr_array_index(table->columns, j);
            PyObject *val = Py_None;

            if (lens[j] > 0 || col->col_type == MDB_BOOL || col->col_type == MDB_BYTE || col->col_type == MDB_INT || col->col_type == MDB_LONGINT || col->col_type == MDB_FLOAT || col->col_type == MDB_DOUBLE) {
                if (col->col_type == MDB_OLE) {
                    size_t memo_len = 0;
                    void *memo_data = mdb_ole_read_full(handle_obj->mdb, col, &memo_len);
                    if (memo_data) {
                        char *dest_buf = PyMem_Malloc(memo_len * 2 + 10);
                        int conv_len = mdb_unicode2ascii(handle_obj->mdb, memo_data, memo_len, dest_buf, memo_len * 2 + 10);
                        if (conv_len > 0) {
                            val = PyUnicode_Decode(dest_buf, conv_len, "utf-8", "replace");
                        } else {
                            val = PyUnicode_Decode((char *)memo_data, memo_len, "utf-8", "replace");
                        }
                        if (!val) { PyErr_Clear(); val = PyUnicode_FromString(""); }
                        PyMem_Free(dest_buf);
                        free(memo_data);
                    } else {
                        val = PyUnicode_FromString("");
                    }
                } else if (col->col_type == MDB_TEXT) {
                    /* For ACCDB, mdb_fetch_row already converts TEXT columns from UTF-16LE
                     * to the system encoding (UTF-8) via mdb_unicode2ascii in data.c.
                     * So bind_ptrs[j] should already contain UTF-8 encoded data.
                     * Use "replace" to handle any invalid bytes gracefully. */
                    val = PyUnicode_Decode((char *)bind_ptrs[j], lens[j], "utf-8", "replace");
                    if (!val) { PyErr_Clear(); val = PyUnicode_FromString(""); }
                } else if (col->col_type == MDB_MEMO) {
                    /* MEMO data is in overflow pages. Use mdb_col_to_string with the page buffer
                     * and the column's current value position/length which were set during fetch. */
                    char *str_val = mdb_col_to_string(handle_obj->mdb, handle_obj->mdb->pg_buf,
                                                      col->cur_value_start, col->col_type, col->cur_value_len);
                    if (str_val) {
                        val = PyUnicode_Decode(str_val, strlen(str_val), "utf-8", "replace");
                        if (!val) { PyErr_Clear(); val = PyUnicode_FromString(""); }
                        g_free(str_val);
                    } else {
                        val = PyUnicode_FromString("");
                    }
                } else {
                    char *str_val = mdb_col_to_string(handle_obj->mdb, bind_ptrs[j], 0, col->col_type, col->col_size);
                    if (str_val) {
                        val = PyUnicode_Decode(str_val, strlen(str_val), "utf-8", "replace");
                        if (!val) { PyErr_Clear(); val = PyUnicode_FromString(""); }
                        g_free(str_val);
                    }
                }
            }

            if (!val) val = Py_None;
            Py_INCREF(val);
            PyTuple_SetItem(row_tuple, j, val);
        }

        PyList_Append(rows_list, row_tuple);
        Py_DECREF(row_tuple);
    }

cleanup:
    for (i = 0; i < table->num_cols; i++) {
        PyMem_Free(bind_ptrs[i]);
    }
    PyMem_Free(bind_ptrs);
    PyMem_Free(lens);
    mdb_free_tabledef(table);

    return rows_list;
}

static void
MdbHandle_dealloc(MdbHandleObject *self)
{
    if (self->mdb) {
        mdb_close(self->mdb);
        self->mdb = NULL;
    }
    if (self->filepath) {
        PyMem_Free(self->filepath);
        self->filepath = NULL;
    }
    Py_TYPE(self)->tp_free((PyObject *)self);
}

static PyObject *
MdbHandle_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    MdbHandleObject *self;
    self = (MdbHandleObject *)type->tp_alloc(type, 0);
    if (self != NULL) {
        self->mdb = NULL;
        self->filepath = NULL;
    }
    return (PyObject *)self;
}

/* Method table */
static PyMethodDef MdbMethods[] = {
    {"open", pymdb_open, METH_VARARGS, "Open an MDB/ACCDB database file."},
    {"close", pymdb_close, METH_VARARGS, "Close database handle."},
    {"list_tables", pymdb_list_tables, METH_VARARGS, "List tables in database."},
    {"get_columns", pymdb_get_columns, METH_VARARGS, "Get columns of a table."},
    {"read_table", pymdb_read_table, METH_VARARGS, "Read all rows from a table."},
    {NULL, NULL, 0, NULL}
};

/* Module definition */
static struct PyModuleDef pymdb_core_module = {
    PyModuleDef_HEAD_INIT,
    "_pymdb_core",
    "Native MDB Tools extension for CPython",
    -1,
    MdbMethods
};

PyMODINIT_FUNC
PyInit__pymdb_core(void)
{
    PyObject *m;

    if (PyType_Ready(&MdbHandleType) < 0)
        return NULL;

    m = PyModule_Create(&pymdb_core_module);
    if (m == NULL)
        return NULL;

    MdbError = PyErr_NewException("_pymdb_core.Error", NULL, NULL);
    MdbDatabaseError = PyErr_NewException("_pymdb_core.DatabaseError", MdbError, NULL);
    MdbOperationalError = PyErr_NewException("_pymdb_core.OperationalError", MdbDatabaseError, NULL);

    Py_INCREF(MdbError);
    Py_INCREF(MdbDatabaseError);
    Py_INCREF(MdbOperationalError);

    PyModule_AddObject(m, "Error", MdbError);
    PyModule_AddObject(m, "DatabaseError", MdbDatabaseError);
    PyModule_AddObject(m, "OperationalError", MdbOperationalError);

    Py_INCREF(&MdbHandleType);
    PyModule_AddObject(m, "Handle", (PyObject *)&MdbHandleType);

    return m;
}

from intbase import InterpreterBase, ErrorType
from brewparse import parse_program

class Interpreter(InterpreterBase):

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp) 

    def run(self, program):

        # generate Abstract Syntax Tree based on program. second argument True to produce a diagram of the AST
        # starts on root node, which is program node
        self.ast = parse_program(program, False)

        # python dictionary, where key = variable name and value = variable value
        self.variable_map = {}

        # get main function
        main_node = self.get_main_from_program(self.ast)
        

        # run main function
        self.run_function(main_node)

    # given a program node, go through its list of functions to get the main function
    def get_main_from_program(self, program_node):

        for node in program_node.dict["functions"]:
            if node.get("name") == "main":
                return node
            
        # if you made it here, there is no main() function
        super().error(ErrorType.NAME_ERROR, "No main() function was found")

    
    # run a function by running each of its statements one by one in first-to-last order
    def run_function(self, function_node):

        for statement_node in function_node.dict["statements"]:
            self.run_statement(statement_node)


    # run a statement by checking if it's a variable definition, assignment, or function call, and calling its respective function
    def run_statement(self, statement_node):

        elem_type = statement_node.elem_type

        # vardef case
        if elem_type == "vardef":
            self.run_statement_vardef(statement_node)

        # assignment case
        elif elem_type == "=":
            self.run_statement_assignment(statement_node)

        # function call case
        elif elem_type == "fcall":
            self.run_statement_fcall(statement_node)


    # if it's a variable definition statement, add it to the variable map
    def run_statement_vardef(self, statement_node):

        var_name = statement_node.dict["name"]

        # if the variable name already exists, return error
        if var_name in self.variable_map.keys():
            super().error(ErrorType.NAME_ERROR, f"Variable {var_name} defined more than once")

        # add new variable to the variable map, with initial value of None
        self.variable_map[var_name] = None


    # if it's an assignment statement, update variable map with new value
    def run_statement_assignment(self, statement_node):

        var_name = statement_node.dict["var"]

        # if the variable name is not defined yet, it's an error
        if var_name not in self.variable_map.keys():
            super().error(ErrorType.NAME_ERROR, f"Variable {var_name} not defined")

        # compute new value
        new_value = self.evaluate_expression(statement_node.dict["expression"])

        # assign new value to variable
        self.variable_map[var_name] = new_value


    # if it's a function call, call that function and return its value
    def run_statement_fcall(self, statement_node):
        return self.call_function_and_return(statement_node)


    # returns the value of the evaluated expression
    def evaluate_expression(self, expression_node):
        
        elem_type = expression_node.elem_type

        if elem_type == "+" or elem_type == "-":

            op1 = self.evaluate_expression(expression_node.dict["op1"])
            op2 = self.evaluate_expression(expression_node.dict["op2"])

            if type(op1) != int or type(op2) != int:
                super().error(ErrorType.TYPE_ERROR, "Operand in binary expression is not an int")

            return self.evaluate_expression_binaryoperator(elem_type, op1, op2)

        elif elem_type == "fcall":
            return self.call_function_and_return(expression_node)

        elif elem_type == "qname":
            var_name = expression_node.dict["name"]
            return self.evaluate_expression_qname(var_name)
        
        elif elem_type == "string":
            return expression_node.dict["val"]
        
        elif elem_type == "int":
            return expression_node.dict["val"]

    
    # return the result of the integer addition or subtraction
    def evaluate_expression_binaryoperator(self, elem_type, op1, op2):

        if elem_type == "+":
            return op1 + op2
        elif elem_type == "-":
            return op1 - op2
        
    # return the result of this function call
    def evaluate_expression_fcall(self, function_node):
        return self.call_function_and_return(function_node)


    # return the value of this variable
    def evaluate_expression_qname(self, var_name):

        if var_name not in self.variable_map.keys():
            super().error(ErrorType.NAME_ERROR, f"Variable {var_name} not defined")

        return self.variable_map[var_name]
    

    # given a function node, call a function, and return its value. if the function has no return type, then return None.
    def call_function_and_return(self, function_node):

        return_value = None

        function_name = function_node.dict["name"]

        if function_name == "print":
            return_value = self.custom_function_print(function_node)

        elif function_name == "inputi":
            
            return_value = self.custom_function_inputi(function_node)

        # trying to call a function that's not print or inputi
        else:
            super().error(ErrorType.NAME_ERROR, f"Function {function_name} has not been defined")

        return return_value
    

    def custom_function_print(self, print_node):

        print_string = ""

        for i in print_node.dict["args"]:
            print_string += str(self.evaluate_expression(i))
        
        super().output(print_string)

    
    def custom_function_inputi(self, inputi_node):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputi_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, f"No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputi_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputi_node.dict["args"][0]))
        
        user_input = super().get_input()

        return int(user_input)

    

if __name__ == "__main__":
    program = """def main() {
             var x;
             x = 5 + 6;
             print("The sum is: ", x);
            }"""
    interpreter = Interpreter()
    interpreter.run(program)

    